from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from datetime import date, timedelta, datetime
from decimal import Decimal
import json
from calendar import monthrange

User = get_user_model()

@login_required
def dashboard(request):
    try:
        from transacciones.models import Transaccion, CategoriaTransaccion
        
        # Estadísticas generales
        total_usuarios = User.objects.count()
        usuarios_activos = User.objects.filter(is_active=True).count()
        
        # CAMBIO: Todas las transacciones del sistema (no filtradas por usuario)
        transacciones_usuario = Transaccion.objects.filter(activa=True)
        total_transacciones = transacciones_usuario.count()
        
        # Balance total en VES (moneda principal)
        ingresos = transacciones_usuario.filter(tipo='ingreso').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        gastos = transacciones_usuario.filter(tipo='gasto').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        balance_total = ingresos - gastos
        
        # Transacciones recientes (últimas 5)
        transacciones_recientes = transacciones_usuario.order_by(
            '-fecha_transaccion', '-fecha_registro'
        )[:5]
        
        # Estadísticas del mes actual
        hoy = date.today()
        primer_dia_mes = hoy.replace(day=1)
        
        transacciones_mes = transacciones_usuario.filter(
            fecha_transaccion__gte=primer_dia_mes
        )
        
        ingresos_mes = transacciones_mes.filter(tipo='ingreso').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        gastos_mes = transacciones_mes.filter(tipo='gasto').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        
        # Obtener todas las categorías para el filtro
        categorias_disponibles = CategoriaTransaccion.objects.all().order_by('nombre')
        
        # Top 5 categorías
        categorias_top = transacciones_usuario.values(
            'categoria__nombre', 
            'categoria__tipo',
            'categoria__id'  # Agregamos el ID para el filtro
        ).annotate(
            total=Sum('monto_ves'),
            cantidad=Count('id')
        ).order_by('-total')[:5]
        
        # Datos para gráficos - últimos 6 meses
        datos_mensuales = []
        for i in range(6):
            fecha_mes = hoy.replace(day=1) - timedelta(days=30*i)
            primer_dia = fecha_mes.replace(day=1)
            ultimo_dia = fecha_mes.replace(day=monthrange(fecha_mes.year, fecha_mes.month)[1])
            
            transacciones_periodo = transacciones_usuario.filter(
                fecha_transaccion__gte=primer_dia,
                fecha_transaccion__lte=ultimo_dia
            )
            
            ingresos_periodo = transacciones_periodo.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            gastos_periodo = transacciones_periodo.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            
            datos_mensuales.append({
                'mes': fecha_mes.strftime('%b %Y'),
                'ingresos': float(ingresos_periodo),
                'gastos': float(gastos_periodo),
                'balance': float(ingresos_periodo - gastos_periodo)
            })
        
        datos_mensuales.reverse()  # Ordenar cronológicamente
        
        # Datos por categoría para gráfico de ingresos (solo ingresos)
        categorias_ingresos_raw = list(transacciones_usuario.filter(tipo='ingreso').values(
            'categoria__nombre'
        ).annotate(
            total=Sum('monto_ves')
        ).order_by('-total')[:8])
        
        # Convertir Decimal a float para categorías de ingresos
        categorias_ingresos = []
        for categoria in categorias_ingresos_raw:
            categorias_ingresos.append({
                'categoria__nombre': categoria['categoria__nombre'],
                'total': float(categoria['total']) if categoria['total'] else 0.0
            })
        
        # Datos por categoría para gráfico de gastos (solo gastos)
        categorias_gastos_raw = list(transacciones_usuario.filter(tipo='gasto').values(
            'categoria__nombre'
        ).annotate(
            total=Sum('monto_ves')
        ).order_by('-total')[:8])
        
        # Convertir Decimal a float para categorías de gastos
        categorias_gastos = []
        for categoria in categorias_gastos_raw:
            categorias_gastos.append({
                'categoria__nombre': categoria['categoria__nombre'],
                'total': float(categoria['total']) if categoria['total'] else 0.0
            })
        
        # Datos semanales para gráfico de flujo semanal (últimas 8 semanas)
        datos_semanales = []
        for i in range(8):
            # Calcular el lunes de la semana
            dias_desde_lunes = hoy.weekday()  # 0 = lunes, 6 = domingo
            fecha_lunes_actual = hoy - timedelta(days=dias_desde_lunes)
            fecha_lunes_semana = fecha_lunes_actual - timedelta(weeks=i)
            fecha_domingo_semana = fecha_lunes_semana + timedelta(days=6)
            
            transacciones_semana = transacciones_usuario.filter(
                fecha_transaccion__gte=fecha_lunes_semana,
                fecha_transaccion__lte=fecha_domingo_semana
            )
            
            ingresos_semana = transacciones_semana.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            gastos_semana = transacciones_semana.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            
            # Formato más claro para las semanas
            semana_label = f"{fecha_lunes_semana.strftime('%d/%m')} - {fecha_domingo_semana.strftime('%d/%m')}"
            
            datos_semanales.append({
                'semana': semana_label,
                'ingresos': float(ingresos_semana),
                'gastos': float(gastos_semana),
                'balance': float(ingresos_semana - gastos_semana)
            })
        
        datos_semanales.reverse()  # Ordenar cronológicamente
        
        # Datos por divisa
        divisas_chart_raw = list(transacciones_usuario.values(
            'divisa'
        ).annotate(
            total=Sum('monto_ves'),
            cantidad=Count('id')
        ).order_by('-total'))
        
        # Convertir Decimal a float para divisas
        divisas_chart = []
        for divisa in divisas_chart_raw:
            divisas_chart.append({
                'divisa': divisa['divisa'],
                'total': float(divisa['total']) if divisa['total'] else 0.0,
                'cantidad': divisa['cantidad']
            })

        context = {
            'total_usuarios': total_usuarios,
            'usuarios_activos': usuarios_activos,
            'total_transacciones': total_transacciones,
            'balance_total': balance_total,
            'transacciones_recientes': transacciones_recientes,
            'ingresos_mes': ingresos_mes,
            'gastos_mes': gastos_mes,
            'balance_mes': ingresos_mes - gastos_mes,
            'categorias_top': categorias_top,
            'categorias_disponibles': categorias_disponibles,  # Para el filtro
            'datos_mensuales_json': json.dumps(datos_mensuales),
            'categorias_ingresos_json': json.dumps(categorias_ingresos),
            'categorias_gastos_json': json.dumps(categorias_gastos),
            'datos_semanales_json': json.dumps(datos_semanales),
            'divisas_chart_json': json.dumps(divisas_chart),
        }
        
        return render(request, 'dashboard/dashboard.html', context)
        
    except ImportError:
        # Valores por defecto si no existe el modelo
        context = {
            'total_usuarios': total_usuarios,
            'usuarios_activos': usuarios_activos,
            'total_transacciones': 0,
            'balance_total': Decimal('0'),
            'transacciones_recientes': [],
            'ingresos_mes': Decimal('0'),
            'gastos_mes': Decimal('0'),
            'balance_mes': Decimal('0'),
            'categorias_top': [],
            'categorias_disponibles': [],
            'datos_mensuales_json': json.dumps([]),
            'categorias_ingresos_json': json.dumps([]),
            'categorias_gastos_json': json.dumps([]),
            'datos_semanales_json': json.dumps([]),
            'divisas_chart_json': json.dumps([]),
        }
        return render(request, 'dashboard/dashboard.html', context)
    
    except Exception as e:
        # En caso de cualquier error, mostrar un dashboard básico
        context = {
            'total_usuarios': 0,
            'usuarios_activos': 0,
            'total_transacciones': 0,
            'balance_total': Decimal('0'),
            'transacciones_recientes': [],
            'ingresos_mes': Decimal('0'),
            'gastos_mes': Decimal('0'),
            'balance_mes': Decimal('0'),
            'categorias_top': [],
            'categorias_disponibles': [],
            'datos_mensuales_json': json.dumps([]),
            'categorias_ingresos_json': json.dumps([]),
            'categorias_gastos_json': json.dumps([]),
            'datos_semanales_json': json.dumps([]),
            'divisas_chart_json': json.dumps([]),
            'error_message': f'Error en el dashboard: {str(e)}'
        }
        return render(request, 'dashboard/dashboard.html', context)

@login_required
def dashboard_data(request):
    """API endpoint para obtener datos del dashboard filtrados"""
    try:
        from transacciones.models import Transaccion
        
        # Obtener parámetros de filtro
        fecha_desde = request.GET.get('fecha_desde')
        fecha_hasta = request.GET.get('fecha_hasta')
        categoria = request.GET.get('categoria')
        tipo = request.GET.get('tipo')
        
        print(f"Filtros recibidos: fecha_desde={fecha_desde}, fecha_hasta={fecha_hasta}, categoria={categoria}, tipo={tipo}")
        
        # CAMBIO: Query base sin filtro por usuario - todas las transacciones del sistema
        transacciones = Transaccion.objects.filter(activa=True)
        
        # Aplicar filtros
        if fecha_desde and fecha_desde.strip():
            try:
                fecha_desde_obj = datetime.strptime(fecha_desde, '%Y-%m-%d').date()
                transacciones = transacciones.filter(fecha_transaccion__gte=fecha_desde_obj)
                print(f"Filtro fecha_desde aplicado: {fecha_desde_obj}")
            except ValueError:
                print(f"Error en formato de fecha_desde: {fecha_desde}")
                
        if fecha_hasta and fecha_hasta.strip():
            try:
                fecha_hasta_obj = datetime.strptime(fecha_hasta, '%Y-%m-%d').date()
                transacciones = transacciones.filter(fecha_transaccion__lte=fecha_hasta_obj)
                print(f"Filtro fecha_hasta aplicado: {fecha_hasta_obj}")
            except ValueError:
                print(f"Error en formato de fecha_hasta: {fecha_hasta}")
                
        if categoria and categoria.strip():
            try:
                categoria_id = int(categoria)
                transacciones = transacciones.filter(categoria_id=categoria_id)
                print(f"Filtro categoria aplicado: {categoria_id}")
            except ValueError:
                print(f"Error en formato de categoria: {categoria}")
                
        if tipo and tipo.strip():
            transacciones = transacciones.filter(tipo=tipo)
            print(f"Filtro tipo aplicado: {tipo}")
        
        print(f"Total transacciones después de filtros: {transacciones.count()}")
        
        # Calcular estadísticas
        ingresos = transacciones.filter(tipo='ingreso').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        gastos = transacciones.filter(tipo='gasto').aggregate(
            total=Sum('monto_ves'))['total'] or Decimal('0')
        
        # Datos por categoría de ingresos
        categorias_ingresos_raw = list(transacciones.filter(tipo='ingreso').values(
            'categoria__nombre'
        ).annotate(
            total=Sum('monto_ves')
        ).order_by('-total')[:10])
        
        # Convertir Decimal a float para ingresos
        categorias_ingresos = []
        for categoria in categorias_ingresos_raw:
            categorias_ingresos.append({
                'categoria__nombre': categoria['categoria__nombre'],
                'total': float(categoria['total']) if categoria['total'] else 0.0
            })
        
        # Datos por categoría de gastos
        categorias_gastos_raw = list(transacciones.filter(tipo='gasto').values(
            'categoria__nombre'
        ).annotate(
            total=Sum('monto_ves')
        ).order_by('-total')[:10])
        
        # Convertir Decimal a float para gastos
        categorias_gastos = []
        for categoria in categorias_gastos_raw:
            categorias_gastos.append({
                'categoria__nombre': categoria['categoria__nombre'],
                'total': float(categoria['total']) if categoria['total'] else 0.0
            })
        
        # Datos por mes (últimos 12 meses o período filtrado)
        if fecha_desde and fecha_hasta:
            try:
                fecha_inicio = datetime.strptime(fecha_desde, '%Y-%m-%d').date()
                fecha_fin = datetime.strptime(fecha_hasta, '%Y-%m-%d').date()
            except:
                fecha_fin = date.today()
                fecha_inicio = fecha_fin - timedelta(days=365)
        else:
            fecha_fin = date.today()
            fecha_inicio = fecha_fin - timedelta(days=365)
        
        datos_temporales = []
        fecha_actual = fecha_inicio.replace(day=1)
        
        while fecha_actual <= fecha_fin:
            ultimo_dia = fecha_actual.replace(day=monthrange(fecha_actual.year, fecha_actual.month)[1])
            
            transacciones_mes = transacciones.filter(
                fecha_transaccion__gte=fecha_actual,
                fecha_transaccion__lte=ultimo_dia
            )
            
            ingresos_mes = transacciones_mes.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            gastos_mes = transacciones_mes.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            
            datos_temporales.append({
                'mes': fecha_actual.strftime('%b %Y'),
                'ingresos': float(ingresos_mes),
                'gastos': float(gastos_mes),
                'balance': float(ingresos_mes - gastos_mes)
            })
            
            # Siguiente mes
            if fecha_actual.month == 12:
                fecha_actual = fecha_actual.replace(year=fecha_actual.year + 1, month=1)
            else:
                fecha_actual = fecha_actual.replace(month=fecha_actual.month + 1)
        
        # Datos semanales filtrados
        hoy = date.today()
        datos_semanales = []
        for i in range(8):
            dias_desde_lunes = hoy.weekday()
            fecha_lunes_actual = hoy - timedelta(days=dias_desde_lunes)
            fecha_lunes_semana = fecha_lunes_actual - timedelta(weeks=i)
            fecha_domingo_semana = fecha_lunes_semana + timedelta(days=6)
            
            transacciones_semana = transacciones.filter(
                fecha_transaccion__gte=fecha_lunes_semana,
                fecha_transaccion__lte=fecha_domingo_semana
            )
            
            ingresos_semana = transacciones_semana.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            gastos_semana = transacciones_semana.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            
            semana_label = f"{fecha_lunes_semana.strftime('%d/%m')} - {fecha_domingo_semana.strftime('%d/%m')}"
            
            datos_semanales.append({
                'semana': semana_label,
                'ingresos': float(ingresos_semana),
                'gastos': float(gastos_semana),
                'balance': float(ingresos_semana - gastos_semana)
            })
        
        datos_semanales.reverse()
        
        response_data = {
            'success': True,
            'data': {
                'ingresos_total': float(ingresos),
                'gastos_total': float(gastos),
                'balance_total': float(ingresos - gastos),
                'categorias_ingresos': categorias_ingresos,
                'categorias_gastos': categorias_gastos,
                'temporal': datos_temporales,
                'semanales': datos_semanales,
                'total_transacciones': transacciones.count()
            }
        }
        
        print(f"Respuesta enviada: {len(response_data['data']['temporal'])} meses, {len(response_data['data']['semanales'])} semanas")
        
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"Error en dashboard_data: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
