from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.csrf import ensure_csrf_cookie
from .forms import UsuarioRegistroForm, UsuarioEditarForm, CambiarPasswordForm
import json

# Obtener el modelo de usuario personalizado
User = get_user_model()

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.is_active:
                login(request, user)
                messages.success(request, f'Bienvenido {user.get_full_name() or user.username}')
                return redirect('dashboard')
            else:
                messages.error(request, 'Tu cuenta está desactivada. Contacta al administrador.')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos. Por favor verifica tus credenciales.')
    
    return render(request, 'usuarios/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión exitosamente.')
    return redirect('login')

def es_supervisor(user):
    """Función para verificar si el usuario es supervisor"""
    return user.is_authenticated and hasattr(user, 'rol') and user.rol == 'supervisor'

@login_required
@user_passes_test(es_supervisor, login_url='dashboard')
@ensure_csrf_cookie
def gestionar_usuarios(request):
    """Vista para gestionar usuarios - solo para supervisores"""
    # Filtros
    buscar = request.GET.get('buscar', '')
    rol_filtro = request.GET.get('rol', '')
    estado_filtro = request.GET.get('estado', '')
    
    # Query base con ordenamiento explícito
    usuarios = User.objects.all().order_by('-date_joined')
    
    # Aplicar filtros
    if buscar:
        usuarios = usuarios.filter(
            Q(username__icontains=buscar) |
            Q(first_name__icontains=buscar) |
            Q(last_name__icontains=buscar) |
            Q(email__icontains=buscar)
        )
    
    if rol_filtro:
        usuarios = usuarios.filter(rol=rol_filtro)
    
    if estado_filtro:
        if estado_filtro == 'activo':
            usuarios = usuarios.filter(is_active=True)
        elif estado_filtro == 'inactivo':
            usuarios = usuarios.filter(is_active=False)
    
    # Paginación
    paginator = Paginator(usuarios, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estadísticas
    total_usuarios = User.objects.count()
    usuarios_activos = User.objects.filter(is_active=True).count()
    supervisores_count = User.objects.filter(rol='supervisor').count()
    contadores_count = User.objects.filter(rol='contador').count()
    
    context = {
        'page_obj': page_obj,
        'usuarios': page_obj.object_list,
        'total_usuarios': total_usuarios,
        'usuarios_activos': usuarios_activos,
        'supervisores': supervisores_count,
        'contadores': contadores_count,
        'supervisores_count': supervisores_count,
        'contadores_count': contadores_count,
        'filtros': {
            'buscar': buscar,
            'rol': rol_filtro,
            'estado': estado_filtro,
        }
    }
    return render(request, 'usuarios/gestionar.html', context)

@login_required
@user_passes_test(es_supervisor, login_url='dashboard')
def crear_usuario(request):
    """Vista para crear nuevos usuarios - solo para supervisores"""
    if request.method == 'POST':
        form = UsuarioRegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Usuario {user.username} creado exitosamente.')
            return redirect('gestionar_usuarios')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = UsuarioRegistroForm()
    
    context = {
        'form': form,
        'title': 'Crear Usuario'
    }
    return render(request, 'usuarios/crear.html', context)

@login_required
@user_passes_test(es_supervisor, login_url='dashboard')
def editar_usuario(request, user_id):
    """Vista para editar usuarios existentes - solo para supervisores"""
    usuario = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UsuarioEditarForm(request.POST, instance=usuario)
        password_form = CambiarPasswordForm(request.POST)
        
        # Verificar si se está intentando cambiar la contraseña
        cambiar_password = request.POST.get('cambiar_password') == 'on'
        
        if form.is_valid():
            # Guardar los datos del usuario
            form.save()
            
            # Si se marcó cambiar contraseña, validar y cambiar
            if cambiar_password:
                if password_form.is_valid():
                    nueva_password = password_form.cleaned_data['nueva_password']
                    usuario.set_password(nueva_password)
                    usuario.save()
                    messages.success(request, f'Usuario {usuario.username} y su contraseña actualizados exitosamente.')
                else:
                    messages.error(request, 'Por favor corrige los errores en la contraseña.')
                    context = {
                        'form': form,
                        'password_form': password_form,
                        'usuario_editando': usuario,
                        'title': f'Editar Usuario: {usuario.username}'
                    }
                    return render(request, 'usuarios/editar.html', context)
            else:
                messages.success(request, f'Usuario {usuario.username} actualizado exitosamente.')
            
            return redirect('gestionar_usuarios')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = UsuarioEditarForm(instance=usuario)
        password_form = CambiarPasswordForm()
    
    context = {
        'form': form,
        'password_form': password_form,
        'usuario_editando': usuario,
        'title': f'Editar Usuario: {usuario.username}'
    }
    return render(request, 'usuarios/editar.html', context)

@login_required
@user_passes_test(es_supervisor, login_url='dashboard')
def toggle_usuario_activo(request, user_id):
    """API endpoint para activar/desactivar usuarios"""
    if request.method == 'POST':
        try:
            usuario = get_object_or_404(User, id=user_id)
            
            # No permitir que un supervisor se desactive a sí mismo
            if usuario == request.user:
                return JsonResponse({
                    'success': False,
                    'message': 'No puedes cambiar tu propio estado.'
                })
            
            usuario.is_active = not usuario.is_active
            usuario.save()
            
            estado = 'activado' if usuario.is_active else 'desactivado'
            return JsonResponse({
                'success': True,
                'message': f'Usuario {usuario.username} {estado} exitosamente.',
                'nuevo_estado': usuario.is_active
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error al cambiar el estado del usuario: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Método no permitido.'})

@login_required
@user_passes_test(es_supervisor, login_url='dashboard')
def eliminar_usuario(request, user_id):
    """Vista para eliminar usuarios - solo para supervisores"""
    usuario = get_object_or_404(User, id=user_id)
    
    # No permitir que un supervisor se elimine a sí mismo
    if usuario == request.user:
        messages.error(request, 'No puedes eliminar tu propio usuario.')
        return redirect('gestionar_usuarios')
    
    if request.method == 'POST':
        username = usuario.username
        usuario.delete()
        messages.success(request, f'Usuario {username} eliminado exitosamente.')
        return redirect('gestionar_usuarios')
    
    context = {
        'usuario_eliminar': usuario
    }
    return render(request, 'usuarios/eliminar.html', context)
