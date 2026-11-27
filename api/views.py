"""
VISTAS Y ENDPOINTS (API/VIEWS.PY) - PLATAFORMA DE OPERACIONES KOTODUO

Soporta los dos roles del sistema:
- ADMINISTRADOR: Acceso completo (Dashboard, Inventario, Proyectos, Auditoría, Usuarios).
- COLABORADOR: Acceso operativo (Dashboard, Inventario para actualizar stock, Proyectos).
"""

import csv
from datetime import datetime
from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction, models
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import CustomUser, Insumo, Proyecto, AuditoriaLog
from .serializers import (
    CustomUserSerializer, InsumoSerializer,
    ProyectoSerializer, AuditoriaLogSerializer
)


# ==============================================================================
# 1. HELPERS Y PERMISOS RBAC (ADMINISTRADOR / COLABORADOR)
# ==============================================================================

def es_administrador(user):
    return user.is_authenticated and (
        user.is_staff or getattr(user, 'role', None) == 'ADMINISTRADOR'
    )


class IsAdministrador(permissions.BasePermission):
    """Permite acceso exclusivo al rol ADMINISTRADOR."""
    def has_permission(self, request, view):
        return es_administrador(request.user)


class IsAdminOrColaboradorOperativo(permissions.BasePermission):
    """
    Administrador tiene control total (CRUD).
    Colaborador puede consultar (GET), crear y actualizar (POST/PUT/PATCH),
    pero no eliminar (DELETE) registros maestros.
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method == 'DELETE':
            return es_administrador(request.user)
        return True


def _contexto_base_sidebar(request):
    """Variables compartidas por todas las vistas con el sidebar de Kotoduo."""
    insumos_criticos = Insumo.objects.filter(stock_actual__lte=models.F('nivel_minimo')).count()
    return {
        'es_admin': es_administrador(request.user),
        'insumos_criticos_count': insumos_criticos,
        'usuario_actual': request.user,
    }


# ==============================================================================
# 2. ENDPOINTS API REST (DRF VIEWSETS - /api/v1/)
# ==============================================================================

class DashboardSummaryAPIView(APIView):
    """Endpoint REST que entrega las métricas consolidadas del Dashboard."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        proyectos_activos = Proyecto.objects.exclude(estado='ENTREGADO').count()
        insumos_criticos = Insumo.objects.filter(stock_actual__lte=models.F('nivel_minimo')).count()
        movimientos_count = AuditoriaLog.objects.count()
        return Response({
            'proyectos_activos': proyectos_activos,
            'insumos_criticos': insumos_criticos,
            'movimientos_registrados': movimientos_count,
            'rol': request.user.role,
        })


class InsumoViewSet(viewsets.ModelViewSet):
    """
    API REST para el módulo Inventario (/api/v1/insumos/).
    Soporta búsqueda por nombre/categoría, actualización rápida de stock y exportación CSV.
    """
    queryset = Insumo.objects.all()
    serializer_class = InsumoSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrColaboradorOperativo]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['categoria', 'unidad']
    search_fields = ['nombre', 'categoria']
    ordering_fields = ['id', 'nombre', 'stock_actual', 'fecha_actualizacion']

    @action(detail=False, methods=['get'])
    def criticos(self, request):
        """Devuelve insumos cuyo stock_actual <= nivel_minimo."""
        qs = self.get_queryset().filter(stock_actual__lte=models.F('nivel_minimo'))
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post', 'patch'])
    @transaction.atomic
    def actualizar_stock(self, request, pk=None):
        """Actualiza el stock de un insumo y deja registro automático en Auditoría."""
        insumo = Insumo.objects.select_for_update().get(pk=pk)
        try:
            nuevo_stock = int(request.data.get('stock_actual'))
        except (TypeError, ValueError):
            return Response({"error": "Debe ingresar un número entero válido."}, status=status.HTTP_400_BAD_REQUEST)

        if nuevo_stock < 0:
            return Response({"error": "El stock no puede ser negativo."}, status=status.HTTP_400_BAD_REQUEST)

        stock_previo = insumo.stock_actual
        insumo.stock_actual = nuevo_stock
        insumo.save()

        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Actualizó stock",
            recurso_afectado=insumo.nombre,
            detalle=f"Stock actualizado a {insumo.stock_actual} {insumo.unidad}",
            metadata={'stock_previo': stock_previo, 'stock_nuevo': insumo.stock_actual}
        )
        return Response(self.get_serializer(insumo).data)

    @action(detail=False, methods=['get'], permission_classes=[IsAdministrador])
    def exportar_csv(self, request):
        """Exportación de inventario a CSV (solo Administrador)."""
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="inventario_kotoduo.csv"'
        writer = csv.writer(response)
        writer.writerow(['Insumo', 'Categoría', 'Stock Actual', 'Unidad', 'Nivel Mínimo', 'Estado'])
        for ins in self.get_queryset():
            writer.writerow([ins.nombre, ins.categoria, ins.stock_actual, ins.unidad, ins.nivel_minimo, ins.estado_label])
        return response


class ProyectoViewSet(viewsets.ModelViewSet):
    """
    API REST para el módulo Proyectos (/api/v1/proyectos/).
    Permite crear proyectos y avanzar su estado/progreso.
    """
    queryset = Proyecto.objects.all()
    serializer_class = ProyectoSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrColaboradorOperativo]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'tipo_trabajo']
    search_fields = ['nombre', 'cliente', 'tipo_trabajo']
    ordering_fields = ['fecha_entrega', 'progreso', 'fecha_creacion']

    @action(detail=True, methods=['post', 'patch'])
    @transaction.atomic
    def actualizar_estado(self, request, pk=None):
        """
        Avanza al siguiente estado o asigna uno específico (EN_DISENO, EN_PRODUCCION, LISTO_ENTREGA, ENTREGADO).
        """
        proyecto = Proyecto.objects.select_for_update().get(pk=pk)
        estado_previo = proyecto.get_estado_display()
        nuevo_estado = request.data.get('estado')

        if nuevo_estado:
            if nuevo_estado not in dict(Proyecto.ESTADO_CHOICES):
                return Response({"error": "Estado de proyecto inválido."}, status=status.HTTP_400_BAD_REQUEST)
            proyecto.estado = nuevo_estado
            proyecto.progreso = int(request.data.get(
                'progreso',
                Proyecto.PROGRESO_POR_ESTADO.get(nuevo_estado, proyecto.progreso)
            ))
        else:
            proyecto.avanzar_estado()

        proyecto.save()

        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Actualizó proyecto",
            recurso_afectado=proyecto.nombre,
            detalle=f"Estado actualizado: {estado_previo} → {proyecto.get_estado_display()} ({proyecto.progreso}%)",
            metadata={'estado': proyecto.estado, 'progreso': proyecto.progreso}
        )
        return Response(self.get_serializer(proyecto).data)


class AuditoriaLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API REST de solo lectura para la vista Auditoría (/api/v1/auditoria/).
    """
    queryset = AuditoriaLog.objects.select_related('usuario').all()
    serializer_class = AuditoriaLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['usuario', 'accion']
    search_fields = ['accion', 'recurso_afectado', 'detalle', 'usuario__nombre_completo', 'usuario__username']


class CustomUserViewSet(viewsets.ModelViewSet):
    """
    API REST para el módulo Usuarios (/api/v1/usuarios/).
    Exclusivo para rol ADMINISTRADOR.
    """
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdministrador]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['role', 'is_active']
    search_fields = ['nombre_completo', 'username', 'email']


# ==============================================================================
# 3. VISTAS WEB / TEMPLATES HTML (COTODUO UI)
# ==============================================================================

def login_web_view(request):
    """Pantalla de acceso (Captura 1: 'Qué bueno tenerte de vuelta.')."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username_input = request.POST.get('username', '').strip()
        user_obj = CustomUser.objects.filter(username=username_input).first()

        if user_obj and user_obj.bloqueado_por_intentos:
            messages.error(request, "Cuenta bloqueada por seguridad tras 5 intentos fallidos.")
            return render(request, 'login.html', {'form': AuthenticationForm()})

        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            user.intentos_fallidos = 0
            user.save()
            login(request, user)
            return redirect('dashboard')
        else:
            if user_obj:
                user_obj.intentos_fallidos += 1
                if user_obj.intentos_fallidos >= 5:
                    user_obj.bloqueado_por_intentos = True
                user_obj.save()
            messages.error(request, "Usuario o contraseña incorrectos.")
    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


def logout_web_view(request):
    logout(request)
    return redirect('login_web')


@login_required(login_url='login_web')
def dashboard_view(request):
    """Vista Dashboard (Captura 2: KPIs, Proyectos en marcha y Actividad reciente)."""
    context = _contexto_base_sidebar(request)
    proyectos_en_marcha = Proyecto.objects.exclude(estado='ENTREGADO')
    actividad_reciente = AuditoriaLog.objects.select_related('usuario').all()[:6]

    context.update({
        'active_menu': 'dashboard',
        'proyectos_activos_count': proyectos_en_marcha.count(),
        'movimientos_count': AuditoriaLog.objects.count(),
        'proyectos_en_marcha': proyectos_en_marcha,
        'actividad_reciente': actividad_reciente,
    })
    return render(request, 'dashboard.html', context)


@login_required(login_url='login_web')
def inventario_web_view(request):
    """Vista Inventario (Captura 3 y Modal Agregar insumo Captura 4)."""
    context = _contexto_base_sidebar(request)
    q = request.GET.get('q', '').strip()

    insumos = Insumo.objects.all()
    if q:
        insumos = insumos.filter(models.Q(nombre__icontains=q) | models.Q(categoria__icontains=q))

    context.update({
        'active_menu': 'inventario',
        'insumos': insumos,
        'total_insumos': Insumo.objects.count(),
        'query': q,
        'categorias': Insumo.CATEGORIA_CHOICES,
        'unidades': Insumo.UNIDAD_CHOICES,
    })
    return render(request, 'inventario.html', context)


@login_required(login_url='login_web')
@transaction.atomic
def crear_insumo_web(request):
    """Procesa el modal 'Agregar insumo'."""
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        categoria = request.POST.get('categoria', 'Textil')
        unidad = request.POST.get('unidad', 'unidades')
        stock_actual = max(0, int(request.POST.get('stock_actual') or 0))
        nivel_minimo = max(0, int(request.POST.get('nivel_minimo') or 5))

        if not nombre:
            messages.error(request, "El nombre del insumo es obligatorio.")
            return redirect('inventario_web')

        if Insumo.objects.filter(nombre__iexact=nombre).exists():
            messages.error(request, f"El insumo '{nombre}' ya existe en el inventario.")
            return redirect('inventario_web')

        insumo = Insumo.objects.create(
            nombre=nombre,
            categoria=categoria,
            unidad=unidad,
            stock_actual=stock_actual,
            nivel_minimo=nivel_minimo
        )
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Agregó insumo",
            recurso_afectado=insumo.nombre,
            detalle=f"Se registraron {insumo.stock_actual} {insumo.unidad}",
            metadata={'stock_nuevo': insumo.stock_actual, 'unidad': insumo.unidad}
        )
        messages.success(request, f"Insumo '{insumo.nombre}' agregado correctamente.")

    return redirect('inventario_web')


@login_required(login_url='login_web')
@transaction.atomic
def editar_insumo_web(request, pk):
    """Actualiza stock o datos de un insumo desde la fila de Inventario."""
    insumo = get_object_or_404(Insumo, pk=pk)
    if request.method == 'POST':
        stock_previo = insumo.stock_actual
        nuevo_stock = max(0, int(request.POST.get('stock_actual', stock_previo)))
        nivel_minimo = max(0, int(request.POST.get('nivel_minimo', insumo.nivel_minimo)))

        insumo.stock_actual = nuevo_stock
        insumo.nivel_minimo = nivel_minimo
        if es_administrador(request.user):
            insumo.nombre = request.POST.get('nombre', insumo.nombre).strip() or insumo.nombre
            insumo.categoria = request.POST.get('categoria', insumo.categoria)
            insumo.unidad = request.POST.get('unidad', insumo.unidad)
        insumo.save()

        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Actualizó stock",
            recurso_afectado=insumo.nombre,
            detalle=f"Stock actualizado a {insumo.stock_actual} {insumo.unidad}",
            metadata={'stock_previo': stock_previo, 'stock_nuevo': insumo.stock_actual}
        )
        messages.success(request, f"Stock de '{insumo.nombre}' actualizado a {insumo.stock_actual} {insumo.unidad}.")

    return redirect('inventario_web')


@login_required(login_url='login_web')
@transaction.atomic
def eliminar_insumo_web(request, pk):
    """Elimina un insumo (exclusivo Administrador)."""
    if not es_administrador(request.user):
        messages.error(request, "Solo un Administrador puede eliminar insumos.")
        return redirect('inventario_web')

    insumo = get_object_or_404(Insumo, pk=pk)
    if request.method == 'POST':
        nombre = insumo.nombre
        insumo.delete()
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Eliminó insumo",
            recurso_afectado=nombre,
            detalle="Insumo retirado del catálogo de inventario"
        )
        messages.info(request, f"Insumo '{nombre}' eliminado.")
    return redirect('inventario_web')


@login_required(login_url='login_web')
def proyectos_web_view(request):
    """Vista Proyectos (Captura 5 y Modal Crear proyecto Captura 6)."""
    context = _contexto_base_sidebar(request)
    proyectos = Proyecto.objects.all()
    en_curso = proyectos.exclude(estado='ENTREGADO').count()
    entregados = proyectos.filter(estado='ENTREGADO').count()

    context.update({
        'active_menu': 'proyectos',
        'proyectos': proyectos,
        'total_proyectos': proyectos.count(),
        'en_curso_count': en_curso,
        'entregados_count': entregados,
        'tipos_trabajo': Proyecto.TIPO_TRABAJO_CHOICES,
        'estados_proyecto': Proyecto.ESTADO_CHOICES,
    })
    return render(request, 'proyectos.html', context)


@login_required(login_url='login_web')
@transaction.atomic
def crear_proyecto_web(request):
    """Procesa el modal 'Crear proyecto'."""
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        cliente = request.POST.get('cliente', '').strip()
        tipo_trabajo = request.POST.get('tipo_trabajo', 'Confección')
        fecha_str = request.POST.get('fecha_entrega', '').strip()

        if not nombre or not cliente or not fecha_str:
            messages.error(request, "Complete nombre, cliente y fecha de entrega.")
            return redirect('proyectos_web')

        try:
            fecha_entrega = datetime.strptime(fecha_str, '%Y-%m-%d').date()
        except ValueError:
            fecha_entrega = datetime.strptime(fecha_str, '%d-%m-%Y').date()

        proyecto = Proyecto.objects.create(
            nombre=nombre,
            cliente=cliente,
            tipo_trabajo=tipo_trabajo,
            fecha_entrega=fecha_entrega,
            estado='EN_DISENO',
            progreso=30,
            creado_por=request.user
        )
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Creó proyecto",
            recurso_afectado=proyecto.nombre,
            detalle=f"Proyecto creado · {proyecto.tipo_trabajo}",
            metadata={'cliente': proyecto.cliente, 'fecha_entrega': str(proyecto.fecha_entrega)}
        )
        messages.success(request, f"Proyecto '{proyecto.nombre}' creado exitosamente.")

    return redirect('proyectos_web')


@login_required(login_url='login_web')
@transaction.atomic
def actualizar_estado_proyecto_web(request, pk):
    """Procesa el botón 'Actualizar estado ->' en cada tarjeta de proyecto."""
    proyecto = get_object_or_404(Proyecto, pk=pk)
    if request.method == 'POST':
        estado_previo = proyecto.get_estado_display()
        nuevo_estado = request.POST.get('estado')

        if nuevo_estado and nuevo_estado in dict(Proyecto.ESTADO_CHOICES):
            proyecto.estado = nuevo_estado
            proyecto.progreso = int(request.POST.get(
                'progreso',
                Proyecto.PROGRESO_POR_ESTADO.get(nuevo_estado, proyecto.progreso)
            ))
        else:
            proyecto.avanzar_estado()

        proyecto.save()
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Actualizó proyecto",
            recurso_afectado=proyecto.nombre,
            detalle=f"Estado: {estado_previo} → {proyecto.get_estado_display()} ({proyecto.progreso}%)",
            metadata={'estado': proyecto.estado, 'progreso': proyecto.progreso}
        )
        messages.success(request, f"Proyecto '{proyecto.nombre}' actualizado a {proyecto.get_estado_display()}.")

    return redirect('proyectos_web')


@login_required(login_url='login_web')
def auditoria_web_view(request):
    """Vista Auditoría (Captura 7: Registro de movimientos)."""
    context = _contexto_base_sidebar(request)
    logs = AuditoriaLog.objects.select_related('usuario').all()
    context.update({
        'active_menu': 'auditoria',
        'logs': logs,
        'total_movimientos': logs.count(),
    })
    return render(request, 'auditoria.html', context)


@login_required(login_url='login_web')
def usuarios_web_view(request):
    """Vista Usuarios (Captura 8 y Modal Agregar usuario Captura 9). Exclusivo Administrador."""
    if not es_administrador(request.user):
        messages.error(request, "Acceso restringido: Solo los Administradores pueden gestionar cuentas.")
        return redirect('dashboard')

    context = _contexto_base_sidebar(request)
    q = request.GET.get('q', '').strip()
    usuarios = CustomUser.objects.all()
    if q:
        usuarios = usuarios.filter(
            models.Q(nombre_completo__icontains=q) | models.Q(username__icontains=q)
        )

    admins_count = CustomUser.objects.filter(role='ADMINISTRADOR').count()
    context.update({
        'active_menu': 'usuarios',
        'usuarios': usuarios,
        'total_usuarios': CustomUser.objects.count(),
        'admins_count': admins_count,
        'roles': CustomUser.ROLE_CHOICES,
        'query': q,
    })
    return render(request, 'usuarios.html', context)


@login_required(login_url='login_web')
@transaction.atomic
def crear_usuario_web(request):
    """Procesa el modal 'Agregar usuario' (Administrador o Colaborador)."""
    if not es_administrador(request.user):
        messages.error(request, "No tiene permisos para crear usuarios.")
        return redirect('dashboard')

    if request.method == 'POST':
        nombre_completo = request.POST.get('nombre_completo', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        role = request.POST.get('role', 'COLABORADOR')

        if not nombre_completo or not username or len(password) < 6:
            messages.error(request, "Complete todos los campos. La contraseña requiere mínimo 6 caracteres.")
            return redirect('usuarios_web')

        if CustomUser.objects.filter(username__iexact=username).exists():
            messages.error(request, f"El nombre de acceso '{username}' ya está registrado.")
            return redirect('usuarios_web')

        if role not in dict(CustomUser.ROLE_CHOICES):
            role = 'COLABORADOR'

        nuevo_user = CustomUser.objects.create_user(
            username=username,
            password=password,
            nombre_completo=nombre_completo,
            role=role,
            is_staff=(role == 'ADMINISTRADOR')
        )
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Agregó usuario",
            recurso_afectado=nuevo_user.display_name,
            detalle=f"Usuario '{nuevo_user.username}' · Rol {nuevo_user.get_role_display()}",
            metadata={'username': nuevo_user.username, 'role': role}
        )
        messages.success(request, f"Usuario '{nuevo_user.display_name}' creado como {nuevo_user.get_role_display()}.")

    return redirect('usuarios_web')


@login_required(login_url='login_web')
@transaction.atomic
def editar_usuario_web(request, pk):
    """Permite editar rol o contraseña de un usuario (exclusivo Administrador)."""
    if not es_administrador(request.user):
        return redirect('dashboard')

    usuario = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        usuario.nombre_completo = request.POST.get('nombre_completo', usuario.nombre_completo).strip()
        role = request.POST.get('role', usuario.role)
        if role in dict(CustomUser.ROLE_CHOICES):
            usuario.role = role
            usuario.is_staff = (role == 'ADMINISTRADOR')
        nueva_pass = request.POST.get('password', '').strip()
        if nueva_pass and len(nueva_pass) >= 6:
            usuario.set_password(nueva_pass)
        usuario.bloqueado_por_intentos = False
        usuario.intentos_fallidos = 0
        usuario.save()
        messages.success(request, f"Cuenta '{usuario.display_name}' actualizada.")

    return redirect('usuarios_web')


@login_required(login_url='login_web')
@transaction.atomic
def eliminar_usuario_web(request, pk):
    """Elimina una cuenta de usuario evitando que el admin elimine su propia sesión."""
    if not es_administrador(request.user):
        return redirect('dashboard')

    usuario = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        if usuario.id == request.user.id:
            messages.error(request, "No puedes eliminar tu propia cuenta activa.")
            return redirect('usuarios_web')
        nombre = usuario.display_name
        usuario.delete()
        AuditoriaLog.objects.create(
            usuario=request.user,
            accion="Eliminó usuario",
            recurso_afectado=nombre,
            detalle="Cuenta eliminada del espacio de trabajo"
        )
        messages.info(request, f"Usuario '{nombre}' eliminado.")
    return redirect('usuarios_web')


def pagina_no_encontrada_view(request, exception=None):
    return render(request, '404.html', status=404)


class CustomTokenObtainPairView(TokenObtainPairView):
    pass