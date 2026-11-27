"""
MODELOS DE DATOS (API/MODELS.PY) - PLATAFORMA DE OPERACIONES KOTODUO

Estructura alineada a las vistas y modales del sistema:
1. CustomUser: Control de acceso con 2 roles (ADMINISTRADOR y COLABORADOR).
2. Insumo: Control de materiales (Textil, Impresión, Letrería, Publicidad) con unidad de medida y nivel mínimo.
3. Proyecto: Planificación y seguimiento de trabajos (En diseño, En producción, Listo para entrega, Entregado).
4. AuditoriaLog: Trazabilidad automática de cada cambio en inventario, proyectos y usuarios.
"""

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class CustomUser(AbstractUser):
    """
    Usuario del espacio de trabajo Kotoduo con dos roles: Administrador y Colaborador.
    """
    ROLE_CHOICES = (
        ('ADMINISTRADOR', 'Administrador'),
        ('COLABORADOR', 'Colaborador'),
    )

    nombre_completo = models.CharField(
        max_length=150,
        blank=True,
        help_text="Nombre completo visible en interfaz y auditoría (ej: Camila Pérez)"
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='COLABORADOR',
        help_text="Rol de acceso en la plataforma (Administrador o Colaborador)"
    )
    intentos_fallidos = models.PositiveIntegerField(default=0)
    bloqueado_por_intentos = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ['id']

    @property
    def display_name(self):
        return self.nombre_completo.strip() or self.get_full_name().strip() or self.username

    @property
    def inicial(self):
        return self.display_name[0].upper() if self.display_name else "K"

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"


class Insumo(models.Model):
    """
    Materiales e insumos del taller Kotoduo (Vista Inventario / Modal Agregar insumo).
    """
    CATEGORIA_CHOICES = (
        ('Textil', 'Textil'),
        ('Impresión', 'Impresión'),
        ('Letrería', 'Letrería'),
        ('Publicidad', 'Publicidad'),
        ('General', 'General'),
    )

    UNIDAD_CHOICES = (
        ('unidades', 'unidades'),
        ('metros', 'metros'),
        ('litros', 'litros'),
        ('rollos', 'rollos'),
        ('planchas', 'planchas'),
        ('cajas', 'cajas'),
    )

    nombre = models.CharField(
        max_length=150,
        unique=True,
        help_text="Nombre del insumo (ej: Tela Azul, Tinta Plotter Negra)"
    )
    categoria = models.CharField(
        max_length=50,
        choices=CATEGORIA_CHOICES,
        default='Textil',
        help_text="Categoría operativa del material"
    )
    unidad = models.CharField(
        max_length=30,
        choices=UNIDAD_CHOICES,
        default='unidades',
        help_text="Unidad de medida del stock (metros, litros, rollos, unidades)"
    )
    stock_actual = models.PositiveIntegerField(
        default=0,
        help_text="Cantidad disponible actualmente"
    )
    nivel_minimo = models.PositiveIntegerField(
        default=5,
        help_text="Umbral mínimo antes de marcar alerta 'Stock bajo'"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Insumo"
        verbose_name_plural = "Insumos"
        ordering = ['id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(stock_actual__gte=0),
                name='insumos_stock_actual_gte_0'
            ),
            models.CheckConstraint(
                condition=models.Q(nivel_minimo__gte=0),
                name='insumos_nivel_minimo_gte_0'
            ),
        ]

    @property
    def necesita_reposicion(self):
        return self.stock_actual <= self.nivel_minimo

    @property
    def estado_label(self):
        return "Stock bajo" if self.necesita_reposicion else "En stock"

    def __str__(self):
        return f"{self.nombre} ({self.stock_actual} {self.unidad})"


class Proyecto(models.Model):
    """
    Planificación y seguimiento de proyectos del taller (Vista Proyectos / Modal Crear proyecto).
    """
    TIPO_TRABAJO_CHOICES = (
        ('Confección', 'Confección'),
        ('Letrería', 'Letrería'),
        ('Publicidad', 'Publicidad'),
        ('Personalizado', 'Personalizado'),
    )

    ESTADO_CHOICES = (
        ('EN_DISENO', 'En diseño'),
        ('EN_PRODUCCION', 'En producción'),
        ('LISTO_ENTREGA', 'Listo para entrega'),
        ('ENTREGADO', 'Entregado'),
    )

    PROGRESO_POR_ESTADO = {
        'EN_DISENO': 30,
        'EN_PRODUCCION': 65,
        'LISTO_ENTREGA': 90,
        'ENTREGADO': 100,
    }

    nombre = models.CharField(
        max_length=150,
        help_text="Nombre del proyecto (ej: Uniformes Colegio San José)"
    )
    cliente = models.CharField(
        max_length=150,
        help_text="Nombre del cliente u organización (ej: Municipalidad de Temuco)"
    )
    tipo_trabajo = models.CharField(
        max_length=40,
        choices=TIPO_TRABAJO_CHOICES,
        default='Confección',
        help_text="Área operativa del proyecto"
    )
    fecha_entrega = models.DateField(help_text="Fecha comprometida de entrega")
    estado = models.CharField(
        max_length=25,
        choices=ESTADO_CHOICES,
        default='EN_DISENO',
        help_text="Etapa actual del flujo de trabajo"
    )
    progreso = models.PositiveIntegerField(
        default=30,
        help_text="Porcentaje de avance (0 a 100)"
    )
    creado_por = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proyectos_creados'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Proyecto"
        verbose_name_plural = "Proyectos"
        ordering = ['fecha_entrega', '-fecha_creacion']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(progreso__gte=0) & models.Q(progreso__lte=100),
                name='proyectos_progreso_0_100'
            ),
        ]

    @property
    def esta_en_curso(self):
        return self.estado != 'ENTREGADO'

    def avanzar_estado(self):
        """Avanza secuencialmente el estado del proyecto y ajusta su porcentaje de progreso."""
        flujo = ['EN_DISENO', 'EN_PRODUCCION', 'LISTO_ENTREGA', 'ENTREGADO']
        if self.estado in flujo:
            idx = flujo.index(self.estado)
            if idx < len(flujo) - 1:
                self.estado = flujo[idx + 1]
                self.progreso = self.PROGRESO_POR_ESTADO[self.estado]

    def __str__(self):
        return f"{self.nombre} - {self.cliente} ({self.get_estado_display()})"


class AuditoriaLog(models.Model):
    """
    Registro de actividad y trazabilidad automática (Vista Auditoría y feed del Dashboard).
    """
    fecha_hora = models.DateTimeField(default=timezone.now, db_index=True)
    usuario = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movimientos_auditoria'
    )
    accion = models.CharField(
        max_length=100,
        help_text="Ej: Actualizó stock, Agregó insumo, Creó proyecto, Agregó usuario"
    )
    recurso_afectado = models.CharField(
        max_length=150,
        help_text="Nombre del insumo, proyecto o usuario afectado"
    )
    detalle = models.CharField(
        max_length=255,
        help_text="Descripción legible (ej: Stock actualizado a 48 metros)"
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Registro de Auditoría"
        verbose_name_plural = "Auditoría"
        ordering = ['-fecha_hora']
        indexes = [
            models.Index(fields=['-fecha_hora'], name='idx_kotoduo_auditoria_desc'),
        ]

    def __str__(self):
        actor = self.usuario.display_name if self.usuario else "Sistema"
        return f"[{self.fecha_hora:%d-%b %H:%M}] {actor} - {self.accion}: {self.recurso_afectado}"