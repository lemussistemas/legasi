import sys

from django.conf import settings
from django.core.checks import Tags, Warning, register


def _en_pruebas():
    return 'test' in sys.argv


@register(Tags.security)
def cookies_seguras_en_produccion(app_configs, **kwargs):
    if _en_pruebas() or settings.DEBUG or settings.SESSION_COOKIE_SECURE:
        return []
    return [
        Warning(
            'Sin DEBUG, la cookie de sesión tiene que ir con Secure.',
            hint='Sirve el espacio por HTTPS y deja DJANGO_SECURE_COOKIES=true.',
            id='config.W001',
        )
    ]


@register(Tags.security)
def correo_real_en_produccion(app_configs, **kwargs):
    if _en_pruebas() or settings.DEBUG or 'console' not in settings.EMAIL_BACKEND:
        return []
    return [
        Warning(
            'El correo sigue en consola. Las invitaciones no salen del servidor.',
            hint='Configura DJANGO_EMAIL_BACKEND con el servidor SMTP real.',
            id='config.W002',
        )
    ]
