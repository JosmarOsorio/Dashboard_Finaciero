from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    ROLES = [
        ('supervisor', 'Supervisor'),
        ('contador', 'Contador'),
    ]
    
    telefono = models.CharField(max_length=20, blank=True, null=True)
    direccion = models.CharField(max_length=200, blank=True, null=True)
    rol = models.CharField(max_length=20, choices=ROLES, default='contador')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.username} - {self.get_rol_display()}"
    
    @property
    def nombre_completo(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    @property
    def es_supervisor(self):
        return self.rol == 'supervisor'
    
    @property
    def es_contador(self):
        return self.rol == 'contador'
    
    @property
    def activo(self):
        return self.is_active