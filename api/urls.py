"""
ENRUTAMIENTO DE LA API REST (API/URLS.PY) - KOTODUO

Endpoints disponibles bajo /api/v1/:
- /api/v1/auth/token/                      -> Login JWT (admin / kotoduo123)
- /api/v1/auth/token/refresh/              -> Refresco de token JWT
- /api/v1/dashboard/resumen/               -> KPIs del Dashboard
- /api/v1/insumos/                         -> CRUD de Inventario
- /api/v1/insumos/criticos/                -> Insumos con stock <= nivel_minimo
- /api/v1/insumos/{id}/actualizar_stock/   -> Ajuste rápido de stock + Auditoría
- /api/v1/insumos/exportar_csv/            -> Exportar inventario CSV (Admin)
- /api/v1/proyectos/                       -> CRUD de Proyectos
- /api/v1/proyectos/{id}/actualizar_estado/-> Avanzar o cambiar estado/progreso
- /api/v1/auditoria/                       -> Historial de movimientos (GET)
- /api/v1/usuarios/                        -> CRUD de Usuarios (Admin)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    InsumoViewSet,
    ProyectoViewSet,
    AuditoriaLogViewSet,
    CustomUserViewSet,
    DashboardSummaryAPIView,
    CustomTokenObtainPairView,
)

router = DefaultRouter()
router.register(r'insumos', InsumoViewSet, basename='insumo')
router.register(r'proyectos', ProyectoViewSet, basename='proyecto')
router.register(r'auditoria', AuditoriaLogViewSet, basename='auditoria')
router.register(r'usuarios', CustomUserViewSet, basename='usuario')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/resumen/', DashboardSummaryAPIView.as_view(), name='api_dashboard_resumen'),
    path('auth/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]