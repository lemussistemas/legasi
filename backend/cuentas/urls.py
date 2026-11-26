from django.urls import path

from .views import (
    ActivarView,
    CodigoView,
    ConfigurarView,
    CuentaAccesoView,
    CuentaAutenticadorView,
    CuentaDetalleView,
    CuentasView,
    CsrfView,
    EntrarView,
    InvitarView,
    PersonasView,
    ReservarUsuarioView,
    SalirView,
    YoView,
)

urlpatterns = [
    path('csrf/', CsrfView.as_view()),
    path('entrar/', EntrarView.as_view()),
    path('codigo/', CodigoView.as_view()),
    path('configurar/', ConfigurarView.as_view()),
    path('salir/', SalirView.as_view()),
    path('yo/', YoView.as_view()),
    path('personas/', PersonasView.as_view()),
    path('cuentas/', CuentasView.as_view()),
    path('cuentas/<int:pk>/', CuentaDetalleView.as_view()),
    path('cuentas/<int:pk>/acceso/', CuentaAccesoView.as_view()),
    path('cuentas/<int:pk>/autenticador/', CuentaAutenticadorView.as_view()),
    path('invitar/', InvitarView.as_view()),
    path('activar/', ActivarView.as_view()),
    path('activar/usuario/', ReservarUsuarioView.as_view()),
]
