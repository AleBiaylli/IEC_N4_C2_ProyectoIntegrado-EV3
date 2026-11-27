"""
CONFIGURACIÓN DE DJANGO ADMIN (API/ADMIN.PY) - KOTODUO
"""

from django.contrib import admin
from django.utils.html import format_html
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Insumo, Proyecto, AuditoriaLog

admin.site.site_header = "Kotoduo · Gestión de Operaciones"
admin.site.site_title = "Kotoduo Admin"
admin.site.index_title = "Panel de Administración"


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('display_name', 'username', 'role_badge', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('nombre_completo', 'username', 'email')
    ordering = ('id',)

    fieldsets = UserAdmin.fieldsets + (
        ('Perfil Kotoduo', {'fields': ('nombre_completo', 'role', 'intentos_fallidos', 'bloqueado_por_intentos')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Perfil Kotoduo', {'fields': ('nombre_completo', 'role')}),
    )

    @admin.display(description='Rol')
    def role_badge(self, obj):
        if obj.role == 'ADMINISTRADOR':
            return format_html(
                '<span style="background-color: #6d5dfc; color: white; padding: 3px 10px; border-radius: 6px; font-weight: bold;">{}</span>',
                'Administrador'
            )
        return format_html(
            '<span style="background-color: #e2e8f0; color: #334155; padding: 3px 10px; border-radius: 6px; font-weight: bold;">{}</span>',
            'Colaborador'
        )


@admin.register(Insumo)
class InsumoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'stock_formateado', 'minimo_formateado', 'estado_badge', 'fecha_actualizacion')
    list_filter = ('categoria', 'unidad')
    search_fields = ('nombre', 'categoria')

    @admin.display(description='Stock Actual')
    def stock_formateado(self, obj):
        return f"{obj.stock_actual} {obj.unidad}"

    @admin.display(description='Nivel Mínimo')
    def minimo_formateado(self, obj):
        return f"{obj.nivel_minimo} {obj.unidad}"

    @admin.display(description='Estado')
    def estado_badge(self, obj):
        if obj.necesita_reposicion:
            return format_html(
                '<span style="background-color: #fef3c7; color: #d97706; padding: 3px 10px; border-radius: 99px; font-weight: bold;">{}</span>',
                '● Stock bajo'
            )
        return format_html(
            '<span style="background-color: #dcfce7; color: #16a34a; padding: 3px 10px; border-radius: 99px; font-weight: bold;">{}</span>',
            '● En stock'
        )


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cliente', 'tipo_trabajo', 'fecha_entrega', 'progreso', 'estado')
    list_filter = ('estado', 'tipo_trabajo', 'fecha_entrega')
    search_fields = ('nombre', 'cliente')


@admin.register(AuditoriaLog)
class AuditoriaLogAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'usuario', 'accion', 'recurso_afectado', 'detalle')
    list_filter = ('accion', 'fecha_hora')
    search_fields = ('accion', 'recurso_afectado', 'detalle', 'usuario__username')
    readonly_fields = ('fecha_hora', 'usuario', 'accion', 'recurso_afectado', 'detalle', 'metadata')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False