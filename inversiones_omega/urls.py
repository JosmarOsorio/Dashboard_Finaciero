from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('transacciones/', include('transacciones.urls')),
    path('reportes/', include('reportes.urls')),
]
