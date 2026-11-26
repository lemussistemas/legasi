import math

from django.db.models import Count, Exists, IntegerField, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce
from rest_framework.exceptions import ValidationError

from cuentas.lugar import mapa_activos
from cuentas.models import User

from .models import Archivo, Asunto, Correo, Mensaje


def cuenta(modelo):
    sub = (
        modelo.objects.filter(asunto=OuterRef('pk'))
        .order_by()
        .values('asunto')
        .annotate(total=Count('pk'))
        .values('total')[:1]
    )
    return Coalesce(Subquery(sub, output_field=IntegerField()), Value(0))


def asuntos_base(user):
    unread = Correo.objects.filter(asunto=OuterRef('pk')).exclude(autor=user).exclude(leido_por=user)
    return (
        Asunto.objects.select_related('lleva', 'creado_por')
        .prefetch_related('personas')
        .annotate(
            n_mensajes=cuenta(Mensaje),
            n_correos=cuenta(Correo),
            n_archivos=cuenta(Archivo),
            sin_leer=Exists(unread),
        )
        .order_by('-actualizado', '-id')
    )


def asuntos_detalle(user):
    return asuntos_base(user).prefetch_related(
        'mensajes__autor',
        'correos__autor',
        'correos__leido_por',
        'archivos__subido_por',
    )


def miembros_activos():
    return User.objects.filter(
        is_active=True,
        role__in=[User.Role.ADMIN, User.Role.MIEMBRO],
    )


def colocar(asunto, personas):
    mapa = mapa_activos()
    puntos = [(mapa[persona.id]['x'], mapa[persona.id]['y']) for persona in personas if persona.id in mapa]
    if puntos:
        cx = sum(point[0] for point in puntos) / len(puntos)
        cy = sum(point[1] for point in puntos) / len(puntos)
        if len(puntos) == 1:
            cx = cx * 0.55 + 50 * 0.45
            cy = cy * 0.55 + 46 * 0.45
    else:
        cx, cy = 50.0, 46.0
    angle = Asunto.objects.count() * 2.399963
    x = cx + math.cos(angle) * 7
    y = cy + math.sin(angle) * 5.5
    for px, py in puntos:
        dx = x - px
        dy = y - py
        dist = math.hypot(dx, dy) or 0.01
        if dist < 8:
            x = px + dx / dist * 8
            y = py + dy / dist * 8
    asunto.pos_x = min(92, max(8, x))
    asunto.pos_y = min(88, max(10, y))


def crear_asunto(*, titulo, descripcion, para_quien, resultado, para_cuando, lleva_id, personas_ids, creador):
    todos = list(miembros_activos())
    if lleva_id is None:
        personas = todos or [creador]
        lleva = None
        compartido = True
    else:
        ids = set(personas_ids or [])
        ids.add(lleva_id)
        personas = list(miembros_activos().filter(id__in=ids))
        if len(personas) != len(ids):
            raise ValidationError({'personas': 'Hay una persona que no tiene acceso.'})
        lleva = next(person for person in personas if person.id == lleva_id)
        todos_ids = {person.id for person in todos}
        compartido = todos_ids.issubset({person.id for person in personas}) and len(todos) > 1
    asunto = Asunto(
        titulo=titulo,
        descripcion=descripcion,
        para_quien=para_quien,
        resultado=resultado,
        para_cuando=para_cuando,
        compartido=compartido,
        lleva=lleva,
        creado_por=creador,
        pos_x=0,
        pos_y=0,
    )
    colocar(asunto, personas)
    asunto.save()
    asunto.personas.set(personas)
    return asunto
