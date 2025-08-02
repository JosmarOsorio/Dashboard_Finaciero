from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

class Banco(models.Model):
    """Modelo para representar bancos"""
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=20, blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = "Banco"
        verbose_name_plural = "Bancos"
        ordering = ['nombre']

class CategoriaTransaccion(models.Model):
    """Modelo para categorías de transacciones"""
    TIPO_CHOICES = [
        ('ingreso', 'Ingreso'),
        ('gasto', 'Gasto'),
    ]
    
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    activa = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"
    
    class Meta:
        verbose_name = "Categoría de Transacción"
        verbose_name_plural = "Categorías de Transacciones"
        ordering = ['tipo', 'nombre']

class TasaCambio(models.Model):
    """Modelo para tasas de cambio de divisas"""
    DIVISA_CHOICES = [
        ('USD', 'Dólar Estadounidense'),
        ('EUR', 'Euro'),
    ]
    
    divisa = models.CharField(max_length=3, choices=DIVISA_CHOICES, unique=True)
    tasa_ves = models.DecimalField(max_digits=12, decimal_places=4)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.divisa}: {self.tasa_ves} VES"
    
    class Meta:
        verbose_name = "Tasa de Cambio"
        verbose_name_plural = "Tasas de Cambio"
        ordering = ['divisa']

class Transaccion(models.Model):
    """Modelo para transacciones financieras"""
    TIPO_CHOICES = [
        ('ingreso', 'Ingreso'),
        ('gasto', 'Gasto'),
    ]
    
    DIVISA_CHOICES = [
        ('VES', 'Bolívares'),
        ('USD', 'Dólares'),
        ('EUR', 'Euros'),
    ]
    
    METODO_PAGO_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('transferencia', 'Transferencia'),
    ]
    
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    categoria = models.ForeignKey(CategoriaTransaccion, on_delete=models.PROTECT)
    descripcion = models.TextField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    divisa = models.CharField(max_length=3, choices=DIVISA_CHOICES, default='VES')
    monto_ves = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_cambio_usada = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    fecha_transaccion = models.DateField()
    metodo_pago = models.CharField(max_length=15, choices=METODO_PAGO_CHOICES, default='efectivo')
    referencia = models.CharField(max_length=100, blank=True, null=True)
    banco_origen = models.ForeignKey(Banco, on_delete=models.PROTECT, related_name='transacciones_origen', null=True, blank=True)
    banco_origen_otro = models.CharField(max_length=100, blank=True, null=True)
    banco_destino = models.ForeignKey(Banco, on_delete=models.PROTECT, related_name='transacciones_destino', null=True, blank=True)
    banco_destino_otro = models.CharField(max_length=100, blank=True, null=True)
    usuario_registro = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    activa = models.BooleanField(default=True)
    
    def save(self, *args, **kwargs):
        # IMPORTANTE: No sobrescribir la lógica del formulario aquí
        # Solo aplicar lógica si no viene del formulario
        if not hasattr(self, '_from_form'):
            if self.divisa == 'VES':
                self.monto_ves = self.monto
                self.tasa_cambio_usada = Decimal('1.0000')
            else:
                # Si ya tiene una tasa guardada, usarla para mantener el valor histórico
                if self.tasa_cambio_usada and self.pk:
                    self.monto_ves = self.monto * self.tasa_cambio_usada
                else:
                    # Si es nueva o no tiene tasa, obtener la tasa actual
                    try:
                        tasa = TasaCambio.objects.get(divisa=self.divisa)
                        self.tasa_cambio_usada = tasa.tasa_ves
                        self.monto_ves = self.monto * tasa.tasa_ves
                    except TasaCambio.DoesNotExist:
                        # Si no hay tasa, usar 1.0 como fallback
                        self.tasa_cambio_usada = Decimal('1.0000')
                        self.monto_ves = self.monto
        
        super().save(*args, **kwargs)
    
    @property
    def monto_formateado(self):
        """Devuelve el monto formateado con el símbolo de la divisa"""
        simbolos = {
            'VES': 'Bs.',
            'USD': '$',
            'EUR': '€',
        }
        return f"{simbolos.get(self.divisa, '')} {self.monto:,.2f}"
    
    @property
    def monto_ves_formateado(self):
        """Devuelve el monto en VES formateado"""
        return f"Bs. {self.monto_ves:,.2f}"
    
    @property
    def banco_origen_nombre(self):
        """Devuelve el nombre del banco de origen, sea de la relación o del campo de texto"""
        if self.banco_origen:
            return self.banco_origen.nombre
        elif self.banco_origen_otro:
            return self.banco_origen_otro
        return "No especificado"
    
    @property
    def banco_destino_nombre(self):
        """Devuelve el nombre del banco de destino, sea de la relación o del campo de texto"""
        if self.banco_destino:
            return self.banco_destino.nombre
        elif self.banco_destino_otro:
            return self.banco_destino_otro
        return "No especificado"
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.categoria.nombre} - {self.monto_formateado}"
    
    class Meta:
        verbose_name = "Transacción"
        verbose_name_plural = "Transacciones"
        ordering = ['-fecha_transaccion', '-fecha_registro']

class SolicitudEliminacion(models.Model):
    """Modelo para solicitudes de eliminación de transacciones"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('aprobada', 'Aprobada'),
        ('rechazada', 'Rechazada'),
    ]
    
    transaccion = models.ForeignKey(Transaccion, on_delete=models.CASCADE)
    usuario_solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='solicitudes_eliminacion'
    )
    motivo = models.TextField()
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='pendiente')
    usuario_revisor = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL,
        null=True, 
        blank=True,
        related_name='revisiones_eliminacion'
    )
    fecha_respuesta = models.DateTimeField(null=True, blank=True)
    comentario_revisor = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Solicitud #{self.id} - {self.transaccion}"
    
    class Meta:
        verbose_name = "Solicitud de Eliminación"
        verbose_name_plural = "Solicitudes de Eliminación"
        ordering = ['-fecha_solicitud']
