from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class ReporteGenerado(models.Model):
    """Modelo para llevar registro de los reportes generados"""
    TIPOS_REPORTE = [
        ('mensual', 'Reporte Mensual'),
        ('anual', 'Reporte Anual'),
        ('categoria', 'Reporte por Categoría'),
        ('periodo', 'Reporte por Período'),
        ('completo', 'Reporte Completo'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reportes_generados')
    tipo_reporte = models.CharField(max_length=20, choices=TIPOS_REPORTE)
    nombre_archivo = models.CharField(max_length=255)
    archivo_pdf = models.FileField(upload_to='reportes/', null=True, blank=True)  # Nuevo campo
    fecha_generacion = models.DateTimeField(default=timezone.now)
    fecha_desde = models.DateField(null=True, blank=True)
    fecha_hasta = models.DateField(null=True, blank=True)
    parametros = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name = 'Reporte Generado'
        verbose_name_plural = 'Reportes Generados'
        ordering = ['-fecha_generacion']
    
    def __str__(self):
        return f"{self.get_tipo_reporte_display()} - {self.usuario.username} - {self.fecha_generacion.strftime('%d/%m/%Y')}"
