"""
URL configuration for IEC_N4_C2_PROYECTOINTEGRADO project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
"""
ENRUTAMIENTO PRINCIPAL (IEC_N4_C2_BACKEND/URLS.PY) - KOTODUO
"""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include, re_path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView
)

from api.views import (
    login_web_view,
    logout_web_view,
    dashboard_view,
    inventario_web_view,
    crear_insumo_web,
    editar_insumo_web,
    eliminar_insumo_web,
    proyectos_web_view,
    crear_proyecto_web,
    actualizar_estado_proyecto_web,
    auditoria_web_view,
    usuarios_web_view,
    crear_usuario_web,
    editar_usuario_web,
    eliminar_usuario_web,
    pagina_no_encontrada_view,
)

admin.site.site_header = "Kotoduo · Gestión de Operaciones"
admin.site.site_title = "Kotoduo Admin"
admin.site.index_title = "Administración de Inventario, Proyectos y Equipo"

handler404 = pagina_no_encontrada_view

def health_check(request):
    return JsonResponse({
        "status": "ok",
        "message": "Kotoduo backend funcionando correctamente"
    })


urlpatterns = [
    # Panel Django Admin
    path('admin/', admin.site.urls),

    path('health/', health_check, name='health_check'),

    # API RESTful v1 & Documentación OpenAPI
    path('api/v1/', include('api.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Autenticación (Captura 1)
    path('', login_web_view, name='home'),
    path('login/', login_web_view, name='login_web'),
    path('logout/', logout_web_view, name='logout_web'),

    # Dashboard (Captura 2)
    path('dashboard/', dashboard_view, name='dashboard'),

    # Inventario (Capturas 3 y 4)
    path('inventario/', inventario_web_view, name='inventario_web'),
    path('inventario/crear/', crear_insumo_web, name='crear_insumo_web'),
    path('inventario/<int:pk>/editar/', editar_insumo_web, name='editar_insumo_web'),
    path('inventario/<int:pk>/eliminar/', eliminar_insumo_web, name='eliminar_insumo_web'),

    # Proyectos (Capturas 5 y 6)
    path('proyectos/', proyectos_web_view, name='proyectos_web'),
    path('proyectos/crear/', crear_proyecto_web, name='crear_proyecto_web'),
    path('proyectos/<int:pk>/actualizar-estado/', actualizar_estado_proyecto_web, name='actualizar_estado_proyecto_web'),

    # Auditoría (Captura 7)
    path('auditoria/', auditoria_web_view, name='auditoria_web'),

    # Usuarios (Capturas 8 y 9 - Solo Administrador)
    path('usuarios/', usuarios_web_view, name='usuarios_web'),
    path('usuarios/crear/', crear_usuario_web, name='crear_usuario_web'),
    path('usuarios/<int:pk>/editar/', editar_usuario_web, name='editar_usuario_web'),
    path('usuarios/<int:pk>/eliminar/', eliminar_usuario_web, name='eliminar_usuario_web'),

    # Catch-all 404
    re_path(r'^.*/$', pagina_no_encontrada_view, name='catch_all_404'),
]