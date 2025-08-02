from django.core.management.base import BaseCommand
from transacciones.models import Transaccion, TasaCambio
from decimal import Decimal

class Command(BaseCommand):
    help = 'Actualiza los montos en VES para transacciones existentes'

    def handle(self, *args, **options):
        # Tasas de cambio por defecto si no existen en la base de datos
        tasas_default = {
            'USD': Decimal('50.00'),
            'EUR': Decimal('54.00'),
            'VES': Decimal('1.00'),
        }
        
        transacciones = Transaccion.objects.all()
        total = transacciones.count()
        
        self.stdout.write(f"Actualizando {total} transacciones...")
        
        for i, transaccion in enumerate(transacciones, 1):
            if transaccion.divisa == 'VES':
                transaccion.monto_ves = transaccion.monto
            elif transaccion.divisa in ['USD', 'EUR']:
                # Intentar obtener la tasa de la base de datos
                try:
                    tasa_obj = TasaCambio.objects.get(divisa=transaccion.divisa)
                    tasa = tasa_obj.tasa_ves
                except TasaCambio.DoesNotExist:
                    # Usar tasa por defecto
                    tasa = tasas_default.get(transaccion.divisa, Decimal('1.00'))
                    self.stdout.write(
                        self.style.WARNING(
                            f"Usando tasa por defecto para {transaccion.divisa}: {tasa}"
                        )
                    )
                
                transaccion.monto_ves = transaccion.monto * tasa
            else:
                # Para divisas no soportadas (como COP), usar el monto original
                self.stdout.write(
                    self.style.ERROR(
                        f"Divisa no soportada: {transaccion.divisa} en transacción {transaccion.id}"
                    )
                )
                transaccion.monto_ves = transaccion.monto
            
            transaccion.save()
            
            if i % 10 == 0:  # Mostrar progreso cada 10 transacciones
                self.stdout.write(f"Procesadas {i}/{total} transacciones...")
        
        self.stdout.write(
            self.style.SUCCESS(f'¡Actualización completada! {total} transacciones procesadas.')
        )