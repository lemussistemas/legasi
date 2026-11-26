import hashlib
import logging

from django.core.cache import cache

logger = logging.getLogger(__name__)

USER_LIMIT = 5
IP_LIMIT = 30
WINDOW = 15 * 60


def client_ip(request):
    # Solo la dirección que ve Django. Una cabecera reenviada se puede
    # falsificar y serviría para saltarse el bloqueo.
    return request.META.get('REMOTE_ADDR', '') or 'local'


def _key(prefix, value):
    digest = hashlib.sha256(value.encode('utf-8')).hexdigest()
    return f'{prefix}:{digest}'


def blocked(request, username):
    ip = client_ip(request)
    user_fails = cache.get(_key('login-user', f'{ip}|{username}'), 0)
    ip_fails = cache.get(_key('login-ip', ip), 0)
    return user_fails >= USER_LIMIT or ip_fails >= IP_LIMIT


def record_failure(request, username):
    ip = client_ip(request)
    if blocked(request, username):
        return
    for key in (_key('login-user', f'{ip}|{username}'), _key('login-ip', ip)):
        cache.set(key, cache.get(key, 0) + 1, WINDOW)
    logger.info('Acceso rechazado para %s desde %s', username, ip)


def clear_failure(request, username):
    ip = client_ip(request)
    cache.delete(_key('login-user', f'{ip}|{username}'))
