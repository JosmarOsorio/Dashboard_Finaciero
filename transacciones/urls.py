from django.urls import path
from . import views

urlpatterns = [
    # Transacciones CRUD
    path('', views.listar_transacciones, name='listar_transacciones'),
    path('nueva/', views.nueva_transaccion, name='nueva_transaccion'),
    path('<int:transaccion_id>/', views.ver_transaccion, name='ver_transaccion'),
    path('<int:transaccion_id>/editar/', views.editar_transaccion, name='editar_transaccion'),
    path('<int:transaccion_id>/eliminar/', views.eliminar_transaccion, name='eliminar_transaccion'),
    
    # APIs para formularios
    path('api/categorias-por-tipo/', views.categorias_por_tipo, name='categorias_por_tipo'),
    path('api/tasas-cambio/', views.obtener_tasas_cambio, name='obtener_tasas_cambio'),
    path('api/tasas-actuales/', views.obtener_tasas_actuales, name='obtener_tasas_actuales'),
    path('api/actualizar-tasas/', views.actualizar_tasas_cambio, name='actualizar_tasas_cambio'),
    
    # Solicitudes de eliminación
    path('<int:transaccion_id>/solicitar-eliminacion/', views.solicitar_eliminacion, name='solicitar_eliminacion'),
    path('mis-solicitudes/', views.mis_solicitudes_eliminacion, name='mis_solicitudes_eliminacion'),
    path('solicitudes-eliminacion/', views.listar_solicitudes_eliminacion, name='listar_solicitudes_eliminacion'),
    path('solicitudes-eliminacion/historial/', views.historial_solicitudes_eliminacion, name='historial_solicitudes_eliminacion'),
    path('solicitudes-eliminacion/<int:solicitud_id>/procesar/', views.procesar_solicitud_eliminacion, name='procesar_solicitud_eliminacion'),
]
