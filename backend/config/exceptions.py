from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated
from rest_framework.views import exception_handler


def api_exception(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        response.status_code = 401
        response.data = {'detail': 'Necesitas entrar para ver esto.'}
        return response
    detail = response.data.get('detail') if isinstance(response.data, dict) else None
    if response.status_code == 403 and detail and str(detail).startswith('CSRF Failed'):
        response.data = {'detail': 'La sesión de seguridad caducó. Recarga la página.'}
    elif response.status_code == 403:
        response.data = {'detail': 'No tienes acceso a esto.'}
    elif response.status_code == 429:
        response.data = {'detail': 'Demasiados intentos. Espera un momento.'}
    return response
