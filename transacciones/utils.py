from decimal import Decimal
from django.db.models import Sum, Count

def obtener_estadisticas_transacciones(queryset):
    """Obtiene estadísticas de un queryset de transacciones"""
    stats = {}
    
    # Total de transacciones
    stats['total_transacciones'] = queryset.count()
    
    # Total de ingresos en VES
    ingresos = queryset.filter(tipo='ingreso').aggregate(
        total=Sum('monto_ves')
    )
    stats['total_ingresos'] = ingresos['total'] or Decimal('0')
    
    # Total de gastos en VES
    gastos = queryset.filter(tipo='gasto').aggregate(
        total=Sum('monto_ves')
    )
    stats['total_gastos'] = gastos['total'] or Decimal('0')
    
    return stats
