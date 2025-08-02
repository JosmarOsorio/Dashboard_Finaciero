from django.core.management.base import BaseCommand
from transacciones.models import TasaCambio
from decimal import Decimal

class Command(BaseCommand):
    help = 'Crea tasas de cambio iniciales'

    def handle(self, *args, **options):
        tasas_iniciales = [
            {'divisa': 'USD', 'tasa_ves': Decimal('50.00')},
            {'divisa': 'EUR', 'tasa_ves': Decimal('54.00')},
        ]
        
        for tasa_data in tasas_iniciales:
            tasa, created = TasaCambio.objects.update_or_create(
                divisa=tasa_data['divisa'],
                defaults={'tasa_ves': tasa_data['tasa_ves']}
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Tasa creada: {tasa}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Tasa actualizada: {tasa}')
                )