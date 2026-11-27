import os
import django
from datetime import date, timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'IEC_N4_C2_backend.settings')
django.setup()

from api.models import CustomUser, Insumo, Proyecto, AuditoriaLog

print("==================================================")
print("   POBLAMIENTO DE DATOS INICIALES - KOTODUO       ")
print("==================================================")

# 1. Usuarios del equipo (Roles: ADMINISTRADOR y COLABORADOR)
admin_alex, created_alex = CustomUser.objects.get_or_create(
    username="alexander.lagos",
    defaults={
        'nombre_completo': "Alexander Lagos",
        'email': "alagos@kotoduo.cl",
        'role': "ADMINISTRADOR",
        'is_staff': True,
        'is_superuser': True,
    }
)
if created_alex:
    admin_alex.set_password("Kotoduo2026!")
    admin_alex.save()

admin_benja, created_benja = CustomUser.objects.get_or_create(
    username="benjamin.baraona",
    defaults={
        'nombre_completo': "Benjamín Baraona",
        'email': "bbaraona@kotoduo.cl",
        'role': "ADMINISTRADOR",
        'is_staff': True,
        'is_superuser': True,
    }
)
if created_benja:
    admin_benja.set_password("Kotoduo2026!")
    admin_benja.save()

colab_camila, created_camila = CustomUser.objects.get_or_create(
    username="camila.perez",
    defaults={
        'nombre_completo': "Camila Pérez",
        'email': "camila@kotoduo.cl",
        'role': "COLABORADOR",
        'is_staff': False,
        'is_superuser': False,
    }
)
if created_camila:
    colab_camila.set_password("Kotoduo2026!")
    colab_camila.save()

print("[✓] Usuarios operativos cargados (2 Administradores, 1 Colaborador).")

# 2. Insumos del inventario Kotoduo
insumos_iniciales = [
    ("Tela Azul", "Textil", "metros", 48, 20),
    ("Tinta Plotter Negra", "Impresión", "litros", 4, 8),
    ("Vinilo Adhesivo", "Impresión", "rollos", 16, 10),
    ("Lienzo PVC", "Impresión", "metros", 7, 12),
]

for nombre, cat, unidad, stock, minimo in insumos_iniciales:
    Insumo.objects.update_or_create(
        nombre=nombre,
        defaults={
            'categoria': cat,
            'unidad': unidad,
            'stock_actual': stock,
            'nivel_minimo': minimo,
        }
    )

print("[✓] 4 Insumos cargados en Inventario.")

# 3. Proyectos en planificación y seguimiento
proyectos_iniciales = [
    ("Uniformes Colegio San José", "Colegio San José", "Confección", date(2026, 12, 13), "EN_PRODUCCION", 65),
    ("Letrero Municipalidad de Temuco", "Municipalidad de Temuco", "Letrería", date(2026, 12, 21), "EN_DISENO", 30),
    ("Pendón Empresa ABC", "Empresa ABC", "Publicidad", date(2026, 11, 29), "LISTO_ENTREGA", 90),
]

for nombre, cliente, tipo, entrega, estado, progreso in proyectos_iniciales:
    Proyecto.objects.update_or_create(
        nombre=nombre,
        defaults={
            'cliente': cliente,
            'tipo_trabajo': tipo,
            'fecha_entrega': entrega,
            'estado': estado,
            'progreso': progreso,
            'creado_por': admin_alex,
        }
    )

print("[✓] 3 Proyectos cargados en Planificación.")

# 4. Registros iniciales de Auditoría
if AuditoriaLog.objects.count() == 0:
    ahora = timezone.now()
    logs_iniciales = [
        (ahora, admin_alex, "Actualizó stock", "Tela Azul", "Stock actualizado a 48 metros"),
        (ahora - timedelta(days=1), colab_camila, "Agregó insumo", "Vinilo Adhesivo", "Se registraron 16 rollos"),
        (ahora - timedelta(days=2), colab_camila, "Actualizó stock", "Lienzo PVC", "Stock actualizado a 7 metros"),
        (ahora - timedelta(days=3), admin_benja, "Creó proyecto", "Uniformes Colegio San José", "Proyecto creado · Confección"),
    ]
    for fecha, usuario, accion, recurso, detalle in logs_iniciales:
        AuditoriaLog.objects.create(
            fecha_hora=fecha,
            usuario=usuario,
            accion=accion,
            recurso_afectado=recurso,
            detalle=detalle,
        )

print("[✓] 4 Movimientos cargados en Auditoría.")
print("==================================================")