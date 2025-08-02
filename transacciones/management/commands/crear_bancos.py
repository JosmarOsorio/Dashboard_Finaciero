from django.core.management.base import BaseCommand
from transacciones.models import Banco

class Command(BaseCommand):
    help = 'Crear bancos iniciales'

    def handle(self, *args, **options):
        bancos = [
        {'nombre': 'BANCO DE VENEZUELA', 'codigo': '0102'},
        {'nombre': '100% BANCO', 'codigo': '0156'},
        {'nombre': 'BANCAMIGA BANCO MICROFINANCIERO C A', 'codigo': '0172'},
        {'nombre': 'BANCARIBE', 'codigo': '0114'},
        {'nombre': 'BANCO ACTIVO', 'codigo': '0171'},
        {'nombre': 'BANCO AGRICOLA DE VENEZUELA', 'codigo': '0166'},
        {'nombre': 'BANCO BICENTENARIO DEL PUEBLO', 'codigo': '0175'},
        {'nombre': 'BANCO CARONI', 'codigo': '0128'},
        {'nombre': 'BANCO DEL TESORO', 'codigo': '0163'},
        {'nombre': 'BANCO EXTERIOR', 'codigo': '0115'},
        {'nombre': 'BANCO FONDO COMUN', 'codigo': '0151'},
        {'nombre': 'BANCO INTERNACIONAL DE DESARROLLO', 'codigo': '0173'},
        {'nombre': 'BANCO MERCANTIL', 'codigo': '0105'},
        {'nombre': 'BANCO NACIONAL DE CREDITO', 'codigo': '0191'},
        {'nombre': 'BANCO PLAZA', 'codigo': '0138'},
        {'nombre': 'BANCO SOFITASA', 'codigo': '0137'},
        {'nombre': 'BANCO VENEZOLANO DE CREDITO', 'codigo': '0104'},
        {'nombre': 'BANCRECER', 'codigo': '0168'},
        {'nombre': 'BANESCO', 'codigo': '0134'},
        {'nombre': 'BANFANB', 'codigo': '0177'},
        {'nombre': 'BANGENTE', 'codigo': '0146'},
        {'nombre': 'BANPLUS', 'codigo': '0174'},
        {'nombre': 'BBVA PROVINCIAL', 'codigo': '0108'},
        {'nombre': 'DELSUR BANCO UNIVERSAL', 'codigo': '0157'},
        {'nombre': 'MI BANCO', 'codigo': '0169'},
        {'nombre': 'N58 BANCO DIGITAL BANCO MICROFINANCIERO S A', 'codigo': '0178'}
        ]

        for banco_data in bancos:
            banco, created = Banco.objects.get_or_create(
                codigo=banco_data['codigo'],
                defaults={'nombre': banco_data['nombre']}
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Banco creado: {banco.nombre}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Banco ya existe: {banco.nombre}')
                )

        self.stdout.write(
            self.style.SUCCESS('Proceso completado')
        )