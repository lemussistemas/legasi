from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ArchivoList, AsuntoViewSet, AvisosView, CorreoList, DescargarArchivo, MarcarLeido

router = DefaultRouter()
router.register('asuntos', AsuntoViewSet, basename='asunto')

urlpatterns = [
    path('avisos/', AvisosView.as_view()),
    path('correos/<int:pk>/leido/', MarcarLeido.as_view()),
    path('correos/', CorreoList.as_view()),
    path('archivos/<int:pk>/', DescargarArchivo.as_view()),
    path('archivos/', ArchivoList.as_view()),
    path('', include(router.urls)),
]
