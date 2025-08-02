from django.core.management.base import BaseCommand
from transacciones.models import TasaCambio, Transaccion

class Command(BaseCommand):
    help = 'Elimina datos relacionados con pesos colombianos (COP)'

    def handle(self, *args, **options):
        # Eliminar tasas de cambio de COP
        tasas_cop = TasaCambio.objects.filter(divisa='COP')
        count_tasas = tasas_cop.count()
        tasas_cop.delete()
        
        if count_tasas > 0:
            self.stdout.write(
                self.style.SUCCESS(f'Eliminadas {count_tasas} tasas de cambio de COP')
            )
        
        # Verificar si hay transacciones en COP
        transacciones_cop = Transaccion.objects.filter(divisa='COP')
        count_transacciones = transacciones_cop.count()
        
        if count_transacciones > 0:
            self.stdout.write(
                self.style.WARNING(f'Se encontraron {count_transacciones} transacciones en COP')
            )
            self.stdout.write(
                self.style.WARNING('Estas transacciones deben ser convertidas manualmente a otra divisa')
            )
            
            # Mostrar las transacciones
            for transaccion in transacciones_cop:
                self.stdout.write(f'  - ID: {transaccion.id}, Monto: {transaccion.monto} COP, Descripción: {transaccion.descripcion[:50]}...')
        else:
            self.stdout.write(
                self.style.SUCCESS('No se encontraron transacciones en COP')
            )