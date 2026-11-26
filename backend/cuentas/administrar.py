from django.contrib.sessions.models import Session
from django.utils import timezone

from trabajo.models import Asunto

from .models import User
from .otp import borrar, dispositivo


def cerrar_sesiones(user):
    uid = str(user.pk)
    for session in Session.objects.all():
        if str(session.get_decoded().get('_auth_user_id')) == uid:
            session.delete()


def soltar_de_proyectos(user):
    for asunto in Asunto.objects.filter(personas=user):
        asunto.personas.remove(user)
    Asunto.objects.filter(lleva=user).update(lleva=None)


def estado_cuenta(user):
    pendiente = user.invitaciones.filter(usado__isnull=True, expira__gt=timezone.now()).exists()
    if user.role == User.Role.ADMIN:
        return 'administrador'
    if pendiente and not user.has_usable_password():
        return 'invitacion'
    if user.is_active:
        return 'activo'
    return 'suspendido'


def ficha_cuenta(user, me):
    estado = estado_cuenta(user)
    return {
        'id': user.id,
        'nombre': user.nombre,
        'username': 'Todavía sin usuario' if estado == 'invitacion' else user.username,
        'email': user.email,
        'estado': estado,
        'autenticador': dispositivo(user, True) is not None,
        'proyectos': user.asuntos.count(),
        'tu': user.pk == me.pk,
    }


def cuentas_visibles():
    return (
        User.objects.filter(role__in=[User.Role.ADMIN, User.Role.MIEMBRO])
        .order_by('id')
    )


def quitar_acceso(user):
    user.is_active = False
    user.save(update_fields=['is_active'])
    soltar_de_proyectos(user)
    cerrar_sesiones(user)


def devolver_acceso(user):
    user.is_active = True
    user.save(update_fields=['is_active'])


def reiniciar_autenticador(user):
    borrar(user)
    cerrar_sesiones(user)
