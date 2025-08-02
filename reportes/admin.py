from django.contrib import admin
from .models import ReporteGenerado

@admin.register(ReporteGenerado)
class ReporteGeneradoAdmin(admin.ModelAdmin):
    list_display = ['tipo_reporte', 'usuario', 'fecha_generacion', 'nombre_archivo']
    list_filter = ['tipo_reporte', 'fecha_generacion']
    search_fields = ['usuario__username', 'nombre_archivo']
    readonly_fields = ['fecha_generacion']
    
    def has_add_permission(self, request):
        return False  # No permitir crear reportes desde el admin
