from django.urls import path
from . import views

urlpatterns = [
    path('', views.reportes_reportes, name='reportes_reportes'),
    path('generar/', views.generar_reporte, name='generar_reporte'),
    path('descargar/<int:reporte_id>/', views.descargar_reporte, name='descargar_reporte'),  # Nueva URL
    path('vista-previa/', views.vista_previa_reporte, name='vista_previa_reporte'),
    path('historial/', views.historial_reportes, name='historial_reportes'),
    path('eliminar/<int:reporte_id>/', views.eliminar_reporte, name='eliminar_reporte'),
]
