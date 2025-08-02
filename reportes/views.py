from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse, Http404
from django.contrib import messages
from django.db.models import Sum, Count, Q
from datetime import date, datetime, timedelta
from decimal import Decimal
import json
from calendar import monthrange
import os

from .models import ReporteGenerado
from .services import ReporteService


@login_required
def reportes_reportes(request):
    """Vista principal de reportes"""
    try:
        from transacciones.models import CategoriaTransaccion
        categorias_disponibles = CategoriaTransaccion.objects.all().order_by('nombre')
    except ImportError:
        categorias_disponibles = []
    
    # Obtener reportes recientes del usuario (solo los suyos)
    reportes_recientes = ReporteGenerado.objects.filter(
        usuario=request.user
    ).order_by('-fecha_generacion')[:10]
    
    context = {
        'categorias_disponibles': categorias_disponibles,
        'reportes_recientes': reportes_recientes,
    }
    
    return render(request, 'reportes/reportes.html', context)


@login_required
def generar_reporte(request):
    """Vista para generar reportes en PDF"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'})
    
    try:
        # Obtener parámetros del formulario
        tipo_reporte = request.POST.get('tipo_reporte')
        fecha_desde = request.POST.get('fecha_desde')
        fecha_hasta = request.POST.get('fecha_hasta')
        categoria_id = request.POST.get('categoria')
        tipo_categoria = request.POST.get('tipo_categoria')  # Nuevo parámetro
        incluir_graficos = request.POST.get('incluir_graficos') == 'on'
        
        print(f"Parámetros recibidos: tipo={tipo_reporte}, desde={fecha_desde}, hasta={fecha_hasta}, categoria={categoria_id}, tipo_categoria={tipo_categoria}")
        
        # Validar parámetros
        if not tipo_reporte:
            return JsonResponse({'success': False, 'error': 'Tipo de reporte requerido'})
        
        # Convertir fechas
        fecha_desde_obj = None
        fecha_hasta_obj = None
        
        if fecha_desde:
            try:
                fecha_desde_obj = datetime.strptime(fecha_desde, '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({'success': False, 'error': 'Formato de fecha desde inválido'})
        
        if fecha_hasta:
            try:
                fecha_hasta_obj = datetime.strptime(fecha_hasta, '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({'success': False, 'error': 'Formato de fecha hasta inválido'})
        
        # Generar el reporte
        reporte_service = ReporteService(request.user)
        
        parametros = {
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
            'categoria_id': categoria_id,
            'tipo_categoria': tipo_categoria,
            'incluir_graficos': incluir_graficos,
        }
        
        print(f"Generando reporte con servicio...")
        
        pdf_response = reporte_service.generar_reporte_pdf(
            tipo_reporte=tipo_reporte,
            fecha_desde=fecha_desde_obj,
            fecha_hasta=fecha_hasta_obj,
            categoria_id=categoria_id,
            incluir_graficos=incluir_graficos,
            parametros=parametros,
            tipo_categoria=tipo_categoria
        )
        
        if pdf_response:
            print("PDF generado exitosamente")
            return pdf_response
        else:
            print("Error: PDF response es None")
            return JsonResponse({'success': False, 'error': 'Error al generar el reporte'})
            
    except Exception as e:
        print(f"Error en generar_reporte: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': f'Error interno: {str(e)}'})


@login_required
def descargar_reporte(request, reporte_id):
    """Descargar un reporte ya generado - Solo reportes del usuario"""
    try:
        reporte = get_object_or_404(ReporteGenerado, id=reporte_id, usuario=request.user)
        
        if reporte.archivo_pdf and os.path.exists(reporte.archivo_pdf.path):
            with open(reporte.archivo_pdf.path, 'rb') as pdf_file:
                response = HttpResponse(pdf_file.read(), content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="{reporte.nombre_archivo}"'
                return response
        else:
            messages.error(request, 'El archivo del reporte no se encuentra disponible.')
            return redirect('historial_reportes')
            
    except Exception as e:
        messages.error(request, f'Error al descargar el reporte: {str(e)}')
        return redirect('historial_reportes')


@login_required
def vista_previa_reporte(request):
    """Vista previa de los datos del reporte - Corregida para todos los usuarios"""
    try:
        from transacciones.models import Transaccion
        
        # Obtener parámetros
        tipo_reporte = request.GET.get('tipo_reporte')
        fecha_desde = request.GET.get('fecha_desde')
        fecha_hasta = request.GET.get('fecha_hasta')
        categoria_id = request.GET.get('categoria')
        tipo_categoria = request.GET.get('tipo_categoria')  # Nuevo parámetro
        
        # Query base - CORREGIDO: mostrar todas las transacciones activas
        transacciones = Transaccion.objects.filter(activa=True)
        
        # Aplicar filtros
        if fecha_desde:
            try:
                fecha_desde_obj = datetime.strptime(fecha_desde, '%Y-%m-%d').date()
                transacciones = transacciones.filter(fecha_transaccion__gte=fecha_desde_obj)
            except ValueError:
                pass
        
        if fecha_hasta:
            try:
                fecha_hasta_obj = datetime.strptime(fecha_hasta, '%Y-%m-%d').date()
                transacciones = transacciones.filter(fecha_transaccion__lte=fecha_hasta_obj)
            except ValueError:
                pass
        
        if categoria_id:
            try:
                categoria_id = int(categoria_id)
                transacciones = transacciones.filter(categoria_id=categoria_id)
            except ValueError:
                pass
        elif tipo_categoria:
            # Filtrar por tipo de transacción
            transacciones = transacciones.filter(tipo=tipo_categoria)
        
        # Calcular estadísticas
        total_transacciones = transacciones.count()
        
        if tipo_categoria == 'ingreso':
            total_ingresos = transacciones.aggregate(total=Sum('monto_ves'))['total'] or Decimal('0')
            total_gastos = Decimal('0')
            balance = total_ingresos
        elif tipo_categoria == 'gasto':
            total_ingresos = Decimal('0')
            total_gastos = transacciones.aggregate(total=Sum('monto_ves'))['total'] or Decimal('0')
            balance = -total_gastos
        else:
            total_ingresos = transacciones.filter(tipo='ingreso').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            total_gastos = transacciones.filter(tipo='gasto').aggregate(
                total=Sum('monto_ves'))['total'] or Decimal('0')
            balance = total_ingresos - total_gastos
        
        # Datos por categoría
        if tipo_categoria:
            categorias_data = list(transacciones.values(
                'categoria__nombre'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10])
            
            # Agregar el tipo para la vista previa
            for cat in categorias_data:
                cat['tipo'] = tipo_categoria
        else:
            categorias_data = list(transacciones.values(
                'categoria__nombre', 'tipo'
            ).annotate(
                total=Sum('monto_ves'),
                cantidad=Count('id')
            ).order_by('-total')[:10])
        
        data = {
            'success': True,
            'estadisticas': {
                'total_transacciones': total_transacciones,
                'total_ingresos': float(total_ingresos),
                'total_gastos': float(total_gastos),
                'balance': float(balance),
            },
            'categorias': [
                {
                    'nombre': cat['categoria__nombre'] or 'Sin categoría',
                    'tipo': cat['tipo'],
                    'total': float(cat['total']),
                    'cantidad': cat['cantidad']
                }
                for cat in categorias_data
            ],
            'tipo_categoria': tipo_categoria
        }
        
        return JsonResponse(data)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def historial_reportes(request):
    """Vista del historial de reportes generados - Solo reportes del usuario"""
    reportes = ReporteGenerado.objects.filter(
        usuario=request.user
    ).order_by('-fecha_generacion')
    
    context = {
        'reportes': reportes,
    }
    
    return render(request, 'reportes/historial.html', context)


@login_required
def eliminar_reporte(request, reporte_id):
    """Eliminar un reporte del historial - Solo reportes del usuario"""
    if request.method == 'POST':
        try:
            reporte = ReporteGenerado.objects.get(
                id=reporte_id,
                usuario=request.user  # Solo permitir eliminar reportes propios
            )
            
            # Eliminar archivo físico si existe
            if reporte.archivo_pdf and os.path.exists(reporte.archivo_pdf.path):
                os.remove(reporte.archivo_pdf.path)
            
            reporte.delete()
            messages.success(request, 'Reporte eliminado correctamente')
        except ReporteGenerado.DoesNotExist:
            messages.error(request, 'Reporte no encontrado')
        except Exception as e:
            messages.error(request, f'Error al eliminar el reporte: {str(e)}')
    
    return redirect('historial_reportes')
