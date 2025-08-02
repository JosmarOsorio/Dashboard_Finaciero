from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, date
import json

from .models import (
    Transaccion, CategoriaTransaccion, TasaCambio, 
    SolicitudEliminacion, Banco
)
from .forms import TransaccionForm, SolicitudEliminacionForm
from .services import TasaCambioService
from .utils import obtener_estadisticas_transacciones

# Obtener el modelo de usuario personalizado
Usuario = get_user_model()

@login_required
def listar_transacciones(request):
    """Vista para listar todas las transacciones con filtros y paginación"""
    
    # Obtener parámetros de filtro
    filtros = {
        'tipo': request.GET.get('tipo', ''),
        'categoria': request.GET.get('categoria', ''),
        'usuario': request.GET.get('usuario', ''),
        'fecha_desde': request.GET.get('fecha_desde', ''),
        'fecha_hasta': request.GET.get('fecha_hasta', ''),
        'buscar': request.GET.get('buscar', ''),
        'orden': request.GET.get('orden', '-id'),  # Cambiado a -id para ordenar por ID descendente
    }
    
    # Construir queryset base
    transacciones = Transaccion.objects.filter(activa=True).select_related(
        'categoria', 'usuario_registro', 'banco_origen', 'banco_destino'
    )
    
    # Aplicar filtros
    if filtros['tipo']:
        transacciones = transacciones.filter(tipo=filtros['tipo'])
    
    if filtros['categoria']:
        transacciones = transacciones.filter(categoria_id=filtros['categoria'])
    
    if filtros['usuario']:
        transacciones = transacciones.filter(usuario_registro_id=filtros['usuario'])
    
    if filtros['fecha_desde']:
        try:
            fecha_desde = datetime.strptime(filtros['fecha_desde'], '%Y-%m-%d').date()
            transacciones = transacciones.filter(fecha_transaccion__gte=fecha_desde)
        except ValueError:
            pass
    
    if filtros['fecha_hasta']:
        try:
            fecha_hasta = datetime.strptime(filtros['fecha_hasta'], '%Y-%m-%d').date()
            transacciones = transacciones.filter(fecha_transaccion__lte=fecha_hasta)
        except ValueError:
            pass
    
    if filtros['buscar']:
        transacciones = transacciones.filter(
            Q(descripcion__icontains=filtros['buscar']) |
            Q(referencia__icontains=filtros['buscar'])
        )
    
    # Aplicar ordenamiento
    if filtros['orden']:
        transacciones = transacciones.order_by(filtros['orden'])
    
    # Calcular estadísticas usando la función de utils.py
    stats = obtener_estadisticas_transacciones(transacciones)
    
    # Asegurarse de que los valores sean numéricos
    total_ingresos = stats.get('total_ingresos') or Decimal('0')
    total_gastos = stats.get('total_gastos') or Decimal('0')
    balance = total_ingresos - total_gastos
    
    # Paginación
    paginator = Paginator(transacciones, 15)  # 15 transacciones por página
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Datos para filtros
    categorias = CategoriaTransaccion.objects.filter(activa=True).order_by('tipo', 'nombre')
    usuarios = Usuario.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username')
    
    context = {
        'transacciones': page_obj,
        'page_obj': page_obj,
        'filtros': filtros,
        'categorias': categorias,
        'usuarios': usuarios,
        'total_ingresos': total_ingresos,
        'total_gastos': total_gastos,
        'balance': balance,
        'total_transacciones': stats.get('total_transacciones') or 0,
    }
    
    return render(request, 'transacciones/listar.html', context)

@login_required
def nueva_transaccion(request):
    """Vista para crear una nueva transacción"""
    
    if request.method == 'POST':
        print("DEBUG - POST data recibida:")
        for key, value in request.POST.items():
            print(f"  {key}: {value}")
        
        form = TransaccionForm(request.POST)
        if form.is_valid():
            print("DEBUG - Formulario válido, guardando...")
            transaccion = form.save(commit=False)
            transaccion.usuario_registro = request.user
            # Marcar que viene del formulario para evitar sobrescritura en el modelo
            transaccion._from_form = True
            transaccion.save()
            
            print(f"DEBUG - Transacción guardada: ID={transaccion.id}, monto={transaccion.monto}, divisa={transaccion.divisa}, tasa={transaccion.tasa_cambio_usada}, monto_ves={transaccion.monto_ves}")
            
            messages.success(request, 'Transacción creada exitosamente.')
            return redirect('listar_transacciones')
        else:
            print("DEBUG - Errores en el formulario:")
            for field, errors in form.errors.items():
                print(f"  {field}: {errors}")
    else:
        form = TransaccionForm()
    
    # Cargar todas las categorías para el formulario inicial
    form.fields['categoria'].queryset = CategoriaTransaccion.objects.filter(activa=True).order_by('tipo', 'nombre')
    
    # Obtener bancos activos para el formulario
    bancos = Banco.objects.filter(activo=True).order_by('nombre')
    
    context = {
        'form': form,
        'title': 'Nueva Transacción',
        'bancos': bancos,
    }
    
    return render(request, 'transacciones/nueva.html', context)

@login_required
def editar_transaccion(request, transaccion_id):
    """Vista para editar una transacción existente"""
    
    transaccion = get_object_or_404(Transaccion, id=transaccion_id, activa=True)
    
    # Verificar permisos
    if not (request.user.rol == 'supervisor' or transaccion.usuario_registro == request.user):
        messages.error(request, 'No tienes permisos para editar esta transacción.')
        return redirect('listar_transacciones')
    
    if request.method == 'POST':
        print("DEBUG - POST data recibida para edición:")
        for key, value in request.POST.items():
            print(f"  {key}: {value}")
        
        form = TransaccionForm(request.POST, instance=transaccion)
        if form.is_valid():
            print("DEBUG - Formulario de edición válido, guardando...")
            transaccion_editada = form.save(commit=False)
            # Marcar que viene del formulario para evitar sobrescritura en el modelo
            transaccion_editada._from_form = True
            transaccion_editada.save()
            
            print(f"DEBUG - Transacción editada: ID={transaccion_editada.id}, monto={transaccion_editada.monto}, divisa={transaccion_editada.divisa}, tasa={transaccion_editada.tasa_cambio_usada}, monto_ves={transaccion_editada.monto_ves}")
            
            messages.success(request, 'Transacción actualizada exitosamente.')
            return redirect('listar_transacciones')
        else:
            print("DEBUG - Errores en el formulario de edición:")
            for field, errors in form.errors.items():
                print(f"  {field}: {errors}")
    else:
        form = TransaccionForm(instance=transaccion)
    
    # Cargar todas las categorías para el formulario de edición
    form.fields['categoria'].queryset = CategoriaTransaccion.objects.filter(activa=True).order_by('tipo', 'nombre')
    
    # Obtener bancos activos para el formulario
    bancos = Banco.objects.filter(activo=True).order_by('nombre')
    
    # Añadir la fecha actual al contexto
    from django.utils import timezone
    
    context = {
        'form': form,
        'title': 'Editar Transacción',
        'transaccion': transaccion,
        'bancos': bancos,
        'today': timezone.now().date(),
    }
    
    return render(request, 'transacciones/editar.html', context)

@login_required
def ver_transaccion(request, transaccion_id):
    """Vista para ver los detalles de una transacción"""
    
    transaccion = get_object_or_404(Transaccion, id=transaccion_id, activa=True)
    
    context = {
        'transaccion': transaccion,
        'title': f'Transacción #{transaccion.id}',
    }
    
    return render(request, 'transacciones/ver.html', context)

@login_required
def eliminar_transaccion(request, transaccion_id):
    """Vista para eliminar una transacción (sistema original)"""
    
    transaccion = get_object_or_404(Transaccion, id=transaccion_id, activa=True)
    
    # Si es supervisor, eliminar directamente
    if request.user.rol == 'supervisor':
        if request.method == 'POST':
            transaccion.activa = False
            transaccion.save()
            messages.success(request, 'Transacción eliminada exitosamente.')
            return redirect('listar_transacciones')
        
        context = {
            'transaccion': transaccion,
            'es_supervisor': True,
        }
        return render(request, 'transacciones/eliminar.html', context)
    
    # Verificar que el usuario puede solicitar eliminación
    if transaccion.usuario_registro != request.user:
        messages.error(request, 'No puedes solicitar la eliminación de esta transacción.')
        return redirect('listar_transacciones')
    
    # Verificar si ya existe una solicitud pendiente
    solicitud_existente = SolicitudEliminacion.objects.filter(
        transaccion=transaccion,
        estado='pendiente'
    ).exists()
    
    if solicitud_existente:
        messages.warning(request, 'Ya existe una solicitud de eliminación pendiente para esta transacción.')
        return redirect('listar_transacciones')
    
    if request.method == 'POST':
        form = SolicitudEliminacionForm(request.POST)
        if form.is_valid():
            solicitud = form.save(commit=False)
            solicitud.transaccion = transaccion
            solicitud.usuario_solicitante = request.user
            solicitud.save()
            
            messages.success(request, 'Solicitud de eliminación enviada exitosamente.')
            return redirect('listar_transacciones')
    else:
        form = SolicitudEliminacionForm()
    
    context = {
        'form': form,
        'transaccion': transaccion,
        'es_supervisor': False,
    }
    
    return render(request, 'transacciones/eliminar.html', context)

@login_required
def categorias_por_tipo(request):
    """API endpoint para obtener categorías filtradas por tipo"""
    
    tipo = request.GET.get('tipo')
    if not tipo:
        return JsonResponse({'error': 'Tipo requerido'}, status=400)
    
    categorias = CategoriaTransaccion.objects.filter(
        tipo=tipo, 
        activa=True
    ).values('id', 'nombre').order_by('nombre')
    
    return JsonResponse(list(categorias), safe=False)

@login_required
def obtener_tasas_cambio(request):
    """API endpoint para obtener las tasas de cambio actuales"""
    
    try:
        tasas = TasaCambio.objects.all().order_by('divisa')
        tasas_data = []
        
        for tasa in tasas:
            tasas_data.append({
                'divisa': tasa.divisa,
                'tasa_ves': float(tasa.tasa_ves),
                'fecha_actualizacion': tasa.fecha_actualizacion.strftime('%d/%m/%Y %H:%M')
            })
        
        ultima_actualizacion = None
        if tasas.exists():
            ultima_tasa = tasas.order_by('-fecha_actualizacion').first()
            ultima_actualizacion = ultima_tasa.fecha_actualizacion.strftime('%d/%m/%Y %H:%M')
        
        return JsonResponse({
            'success': True,
            'tasas': tasas_data,
            'ultima_actualizacion': ultima_actualizacion
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@require_POST
def actualizar_tasas_cambio(request):
    """API endpoint para actualizar las tasas de cambio"""
    
    try:
        # Usar el servicio para actualizar las tasas
        resultado = TasaCambioService.actualizar_tasas_automaticamente()
        
        if resultado['success']:
            return JsonResponse({
                'success': True,
                'message': f'Tasas actualizadas exitosamente. {resultado["actualizadas"]} tasas procesadas.'
            })
        else:
            return JsonResponse({
                'success': False,
                'message': resultado['message']
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al actualizar las tasas: {str(e)}'
        }, status=500)

@login_required
def solicitar_eliminacion(request, transaccion_id):
    """Vista para solicitar la eliminación de una transacción"""
    # Redirigir al sistema de eliminación original
    return eliminar_transaccion(request, transaccion_id)

@login_required
def mis_solicitudes_eliminacion(request):
    """Vista para que los usuarios vean sus solicitudes de eliminación"""
    
    solicitudes = SolicitudEliminacion.objects.filter(
        usuario_solicitante=request.user
    ).select_related('transaccion', 'usuario_revisor').order_by('-fecha_solicitud')
    
    # Paginación
    paginator = Paginator(solicitudes, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'solicitudes': page_obj,
        'page_obj': page_obj,
        'title': 'Mis Solicitudes de Eliminación'
    }
    
    return render(request, 'transacciones/mis_solicitudes.html', context)

@login_required
def listar_solicitudes_eliminacion(request):
    """Vista para que los supervisores vean todas las solicitudes pendientes"""
    
    if request.user.rol != 'supervisor':
        messages.error(request, 'No tienes permisos para acceder a esta página.')
        return redirect('listar_transacciones')
    
    solicitudes = SolicitudEliminacion.objects.filter(
        estado='pendiente'
    ).select_related(
        'transaccion', 'usuario_solicitante'
    ).order_by('-fecha_solicitud')
    
    # Paginación
    paginator = Paginator(solicitudes, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'solicitudes': page_obj,
        'page_obj': page_obj,
        'title': 'Solicitudes de Eliminación Pendientes'
    }
    
    return render(request, 'transacciones/solicitudes_eliminacion.html', context)

@login_required
def historial_solicitudes_eliminacion(request):
    """Vista para que los supervisores vean el historial de solicitudes"""
    
    if request.user.rol != 'supervisor':
        messages.error(request, 'No tienes permisos para acceder a esta página.')
        return redirect('listar_transacciones')
    
    solicitudes = SolicitudEliminacion.objects.exclude(
        estado='pendiente'
    ).select_related(
        'transaccion', 'usuario_solicitante', 'usuario_revisor'
    ).order_by('-fecha_respuesta')
    
    # Paginación
    paginator = Paginator(solicitudes, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'solicitudes': page_obj,
        'page_obj': page_obj,
        'title': 'Historial de Solicitudes de Eliminación'
    }
    
    return render(request, 'transacciones/historial_solicitudes.html', context)

@login_required
def obtener_tasas_actuales(request):
    """API endpoint para obtener las tasas de cambio actuales para transacciones"""
    
    try:
        tasas = {}
        
        # Obtener tasa USD
        try:
            tasa_usd = TasaCambio.objects.get(divisa='USD')
            tasas['USD'] = {
                'tasa': float(tasa_usd.tasa_ves),
                'fecha_actualizacion': tasa_usd.fecha_actualizacion.strftime('%d/%m/%Y %H:%M')
            }
        except TasaCambio.DoesNotExist:
            tasas['USD'] = None
        
        # Obtener tasa EUR
        try:
            tasa_eur = TasaCambio.objects.get(divisa='EUR')
            tasas['EUR'] = {
                'tasa': float(tasa_eur.tasa_ves),
                'fecha_actualizacion': tasa_eur.fecha_actualizacion.strftime('%d/%m/%Y %H:%M')
            }
        except TasaCambio.DoesNotExist:
            tasas['EUR'] = None
        
        return JsonResponse({
            'success': True,
            'tasas': tasas
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
def procesar_solicitud_eliminacion(request, solicitud_id):
    """Vista para que los supervisores procesen solicitudes de eliminación"""
    
    if request.user.rol != 'supervisor':
        messages.error(request, 'No tienes permisos para acceder a esta página.')
        return redirect('listar_transacciones')
    
    solicitud = get_object_or_404(SolicitudEliminacion, id=solicitud_id, estado='pendiente')
    
    if request.method == 'POST':
        accion = request.POST.get('accion')
        comentario = request.POST.get('comentario', '')
        
        if accion not in ['aprobar', 'rechazar']:
            messages.error(request, 'Acción inválida.')
            return redirect('listar_solicitudes_eliminacion')
        
        solicitud.usuario_revisor = request.user
        solicitud.fecha_respuesta = timezone.now()
        solicitud.comentario_revisor = comentario
        
        if accion == 'aprobar':
            solicitud.estado = 'aprobada'
            # Marcar la transacción como inactiva
            solicitud.transaccion.activa = False
            solicitud.transaccion.save()
            messages.success(request, 'Solicitud aprobada y transacción eliminada exitosamente.')
        else:
            solicitud.estado = 'rechazada'
            messages.info(request, 'Solicitud rechazada exitosamente.')
        
        solicitud.save()
        return redirect('listar_solicitudes_eliminacion')
    
    context = {
        'solicitud': solicitud,
        'title': 'Procesar Solicitud de Eliminación'
    }
    
    return render(request, 'transacciones/procesar_solicitud.html', context)
