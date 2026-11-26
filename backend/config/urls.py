from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Espacio'
admin.site.site_title = 'Espacio'
admin.site.index_title = 'Personas'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('cuentas.urls')),
    path('api/', include('trabajo.urls')),
]
