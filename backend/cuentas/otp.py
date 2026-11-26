import base64
import io
from urllib.parse import parse_qs, urlparse

import qrcode
from django_otp.oath import TOTP
from django_otp.plugins.otp_totp.models import TOTPDevice


def dispositivo(user, confirmed):
    return TOTPDevice.objects.filter(user=user, confirmed=confirmed).order_by('id').first()


def preparar(user):
    confirmado = dispositivo(user, True)
    if confirmado:
        return confirmado
    pendiente = dispositivo(user, False)
    if pendiente is None:
        pendiente = TOTPDevice.objects.create(user=user, name='autenticador', confirmed=False)
    return pendiente


def borrar(user):
    TOTPDevice.objects.filter(user=user).delete()


def secreto(device):
    query = parse_qs(urlparse(device.config_url).query)
    return query.get('secret', [''])[0].rstrip('=')


def imagen(device):
    picture = qrcode.make(device.config_url, box_size=6, border=2)
    buffer = io.BytesIO()
    picture.save(buffer, format='PNG')
    encoded = base64.b64encode(buffer.getvalue()).decode('ascii')
    return f'data:image/png;base64,{encoded}'


def codigo_actual(device):
    generador = TOTP(device.bin_key, device.step, device.t0, device.digits, device.drift)
    return f'{generador.token():0{device.digits}d}'


def paquete(device):
    return {'qr': imagen(device), 'secreto': secreto(device)}
