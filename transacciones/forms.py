from django import forms
from django.utils import timezone
from .models import Transaccion, SolicitudEliminacion, CategoriaTransaccion, Banco, TasaCambio
from decimal import Decimal

class TransaccionForm(forms.ModelForm):
    """Formulario para crear y editar transacciones"""
    
    # Campos adicionales para manejar bancos "otros"
    banco_origen_otro = forms.CharField(required=False, max_length=100)
    banco_destino_otro = forms.CharField(required=False, max_length=100)
    
    # Campos para tasas de cambio personalizadas
    usar_tasa_personalizada = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Usar tasa de cambio personalizada"
    )
    
    tasa_personalizada = forms.DecimalField(
        required=False, 
        max_digits=12, 
        decimal_places=4,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.0001',
            'min': '0.0001',
            'placeholder': 'Ej: 36.5000'
        }),
        help_text="Ingrese la tasa de cambio personalizada"
    )
    
    class Meta:
        model = Transaccion
        fields = [
            'tipo', 'categoria', 'descripcion', 'fecha_transaccion',
            'monto', 'divisa', 'metodo_pago', 'referencia',
            'banco_origen', 'banco_destino'
        ]
        widgets = {
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'fecha_transaccion': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'monto': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
            'divisa': forms.Select(attrs={'class': 'form-select'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-select'}),
            'referencia': forms.TextInput(attrs={'class': 'form-control'}),
            'banco_origen': forms.Select(attrs={'class': 'form-select'}),
            'banco_destino': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Establecer fecha actual como valor predeterminado si es un formulario nuevo
        if not self.instance.pk:
            self.fields['fecha_transaccion'].initial = timezone.now().date()
        
        # Establecer fecha máxima como hoy
        self.fields['fecha_transaccion'].widget.attrs['max'] = timezone.now().date().strftime('%Y-%m-%d')
        
        # Cargar todas las categorías activas inicialmente
        self.fields['categoria'].queryset = CategoriaTransaccion.objects.filter(activa=True).order_by('tipo', 'nombre')
        
        # Si es una instancia existente, mantener la categoría seleccionada
        if self.instance.pk and self.instance.categoria:
            # Asegurar que la categoría actual esté disponible
            if not self.fields['categoria'].queryset.filter(id=self.instance.categoria.id).exists():
                # Si la categoría no está en el queryset, agregarla
                categorias_actuales = list(self.fields['categoria'].queryset)
                categorias_actuales.append(self.instance.categoria)
                self.fields['categoria'].queryset = CategoriaTransaccion.objects.filter(
                    id__in=[c.id for c in categorias_actuales]
                ).order_by('tipo', 'nombre')
        
        # Hacer campos de banco opcionales
        self.fields['banco_origen'].required = False
        self.fields['banco_destino'].required = False
        
        # Si es una edición y tiene tasa personalizada, marcar el checkbox
        if self.instance.pk and self.instance.tasa_cambio_usada and self.instance.divisa != 'VES':
            # Verificar si la tasa usada es diferente a la tasa actual del sistema
            try:
                tasa_sistema = TasaCambio.objects.get(divisa=self.instance.divisa)
                if abs(self.instance.tasa_cambio_usada - tasa_sistema.tasa_ves) > Decimal('0.0001'):
                    self.fields['usar_tasa_personalizada'].initial = True
                    self.fields['tasa_personalizada'].initial = self.instance.tasa_cambio_usada
            except TasaCambio.DoesNotExist:
                self.fields['usar_tasa_personalizada'].initial = True
                self.fields['tasa_personalizada'].initial = self.instance.tasa_cambio_usada
    
    def clean(self):
        cleaned_data = super().clean()
        fecha_transaccion = cleaned_data.get('fecha_transaccion')
        metodo_pago = cleaned_data.get('metodo_pago')
        banco_origen = cleaned_data.get('banco_origen')
        banco_destino = cleaned_data.get('banco_destino')
        banco_origen_otro = cleaned_data.get('banco_origen_otro')
        banco_destino_otro = cleaned_data.get('banco_destino_otro')
        divisa = cleaned_data.get('divisa')
        usar_tasa_personalizada = cleaned_data.get('usar_tasa_personalizada')
        tasa_personalizada = cleaned_data.get('tasa_personalizada')
        
        # Validar que la fecha no sea futura
        if fecha_transaccion and fecha_transaccion > timezone.now().date():
            self.add_error('fecha_transaccion', 'La fecha de la transacción no puede ser futura.')
        
        # Validar que se proporcione información bancaria para transferencias
        if metodo_pago == 'transferencia':
            if not banco_origen and not banco_origen_otro:
                self.add_error('banco_origen', 'Debe seleccionar un banco de origen o especificar otro.')
            
            if not banco_destino and not banco_destino_otro:
                self.add_error('banco_destino', 'Debe seleccionar un banco de destino o especificar otro.')
        
        # Validar tasa personalizada
        if usar_tasa_personalizada:
            if not tasa_personalizada:
                self.add_error('tasa_personalizada', 'Debe ingresar una tasa personalizada si marca esta opción.')
            elif tasa_personalizada <= 0:
                self.add_error('tasa_personalizada', 'La tasa debe ser mayor a 0.')
    
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Debug: Imprimir valores para verificar
        print(f"DEBUG - Divisa: {instance.divisa}")
        print(f"DEBUG - Monto: {instance.monto}")
        print(f"DEBUG - Usar tasa personalizada: {self.cleaned_data.get('usar_tasa_personalizada')}")
        print(f"DEBUG - Tasa personalizada: {self.cleaned_data.get('tasa_personalizada')}")
        
        # Manejar bancos "otros"
        if instance.metodo_pago == 'transferencia':
            banco_origen = self.cleaned_data.get('banco_origen')
            banco_origen_otro = self.cleaned_data.get('banco_origen_otro')
            banco_destino = self.cleaned_data.get('banco_destino')
            banco_destino_otro = self.cleaned_data.get('banco_destino_otro')
            
            # Si se seleccionó "otros" para el banco de origen
            if str(banco_origen) == 'otros' or not banco_origen:
                if banco_origen_otro:
                    instance.banco_origen = None
                    instance.banco_origen_otro = banco_origen_otro
            else:
                instance.banco_origen_otro = None
            
            # Si se seleccionó "otros" para el banco de destino
            if str(banco_destino) == 'otros' or not banco_destino:
                if banco_destino_otro:
                    instance.banco_destino = None
                    instance.banco_destino_otro = banco_destino_otro
            else:
                instance.banco_destino_otro = None
        else:
            # Si no es transferencia, limpiar campos de banco
            instance.banco_origen = None
            instance.banco_destino = None
            instance.banco_origen_otro = None
            instance.banco_destino_otro = None
        
        # Manejar tasas de cambio - ESTA ES LA PARTE CRÍTICA
        divisa = instance.divisa
        usar_tasa_personalizada = self.cleaned_data.get('usar_tasa_personalizada', False)
        tasa_personalizada = self.cleaned_data.get('tasa_personalizada')
        
        print(f"DEBUG - Procesando tasa de cambio...")
        print(f"DEBUG - usar_tasa_personalizada: {usar_tasa_personalizada}")
        print(f"DEBUG - tasa_personalizada: {tasa_personalizada}")
        
        if divisa == 'VES':
            # Para bolívares, no hay conversión
            instance.monto_ves = instance.monto
            instance.tasa_cambio_usada = Decimal('1.0000')
            print(f"DEBUG - VES: monto_ves = {instance.monto_ves}, tasa = {instance.tasa_cambio_usada}")
            
        elif usar_tasa_personalizada and tasa_personalizada:
            # Usar tasa personalizada - AQUÍ ESTÁ EL PROBLEMA PRINCIPAL
            instance.tasa_cambio_usada = Decimal(str(tasa_personalizada))
            instance.monto_ves = instance.monto * Decimal(str(tasa_personalizada))
            print(f"DEBUG - Tasa personalizada: tasa = {instance.tasa_cambio_usada}, monto_ves = {instance.monto_ves}")
            
        else:
            # Usar tasa del sistema o mantener la existente si es edición
            if self.instance.pk and self.instance.tasa_cambio_usada and not usar_tasa_personalizada:
                # Es una edición y ya tiene tasa, mantenerla si no se especifica personalizada
                instance.tasa_cambio_usada = self.instance.tasa_cambio_usada
                instance.monto_ves = instance.monto * instance.tasa_cambio_usada
                print(f"DEBUG - Manteniendo tasa existente: tasa = {instance.tasa_cambio_usada}, monto_ves = {instance.monto_ves}")
            else:
                # Es nueva transacción o se quiere usar tasa del sistema
                try:
                    tasa_sistema = TasaCambio.objects.get(divisa=divisa)
                    instance.tasa_cambio_usada = tasa_sistema.tasa_ves
                    instance.monto_ves = instance.monto * tasa_sistema.tasa_ves
                    print(f"DEBUG - Tasa del sistema: tasa = {instance.tasa_cambio_usada}, monto_ves = {instance.monto_ves}")
                except TasaCambio.DoesNotExist:
                    # Si no hay tasa del sistema, usar 1.0 como fallback
                    instance.tasa_cambio_usada = Decimal('1.0000')
                    instance.monto_ves = instance.monto
                    print(f"DEBUG - Fallback: tasa = {instance.tasa_cambio_usada}, monto_ves = {instance.monto_ves}")
        
        if commit:
            instance.save()
            print(f"DEBUG - Transacción guardada con ID: {instance.id}")
            print(f"DEBUG - Valores finales: monto={instance.monto}, divisa={instance.divisa}, tasa={instance.tasa_cambio_usada}, monto_ves={instance.monto_ves}")
        
        return instance

class SolicitudEliminacionForm(forms.ModelForm):
    """Formulario para solicitar la eliminación de una transacción"""
    
    class Meta:
        model = SolicitudEliminacion
        fields = ['motivo']
        widgets = {
            'motivo': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Explique el motivo por el cual solicita la eliminación de esta transacción...'
            }),
        }
