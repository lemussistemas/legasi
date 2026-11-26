import math

from .models import User

# Los primeros puestos no se mueven cuando entra gente nueva.
# Del cuarto en adelante se van llenando anillos hacia el centro.
FIJOS = (
    (18.75, 22.0),
    (81.25, 21.0),
    (51.56, 84.0),
)


def sitio(index):
    if index < len(FIJOS):
        return FIJOS[index]
    extra = index - len(FIJOS)
    slot = extra % 6
    ring = extra // 6
    angle = -math.pi / 2 + (slot + 0.5) * (2 * math.pi / 6)
    radius = 20 + ring * 9
    x = 50 + math.cos(angle) * radius
    y = 46 + math.sin(angle) * radius * 0.78
    for ax, ay in FIJOS:
        dx = x - ax
        dy = y - ay
        dist = math.hypot(dx, dy) or 0.01
        if dist < 12:
            x = ax + dx / dist * 12
            y = ay + dy / dist * 12
    return round(min(92, max(8, x)), 2), round(min(88, max(10, y)), 2)


def mapa_activos():
    personas = User.objects.filter(
        is_active=True,
        role__in=[User.Role.ADMIN, User.Role.MIEMBRO],
    ).order_by('id')
    mapa = {}
    for index, persona in enumerate(personas):
        x, y = sitio(index)
        letra = (persona.nombre or persona.username or '?')[:1].upper()
        mapa[persona.id] = {'x': x, 'y': y, 'tono': index % 8, 'inicial': letra}
    return mapa


def ficha(mapa, user_id):
    return mapa.get(user_id) or {'x': 50.0, 'y': 46.0, 'tono': 0, 'inicial': '?'}
