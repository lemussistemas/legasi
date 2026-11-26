import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework.test import APIClient

from cuentas.models import Invitacion, User
from cuentas.otp import codigo_actual, preparar
from trabajo.models import Asunto, Mensaje

PASSWORD = 'una-clave-larga'


def persona(username, email, password=PASSWORD, active=True, role=User.Role.MIEMBRO, device=True):
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        nombre=username,
        role=role,
        is_active=active,
    )
    if device:
        TOTPDevice.objects.create(user=user, name='autenticador', confirmed=True)
    return user


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AccesoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = persona('ana', 'ana@ejemplo.com')

    def token(self):
        self.client.get('/api/auth/csrf/')
        return self.client.cookies['csrftoken'].value

    def entrar(self, username, password):
        return self.client.post(
            '/api/auth/entrar/',
            {'username': username, 'password': password},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )

    def test_la_contrasena_no_abre_la_sesion(self):
        response = self.entrar('ana', PASSWORD)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['paso'], 'codigo')
        self.assertNotIn('qr', response.data)
        cerrado = self.client.get('/api/auth/yo/')
        self.assertEqual(cerrado.status_code, 401)

    def test_el_codigo_abre_la_sesion(self):
        self.entrar('ana', PASSWORD)
        response = self.client.post(
            '/api/auth/codigo/',
            {'codigo': codigo_actual(self.user.totpdevice_set.get())},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], 'ana')
        self.assertTrue(response.cookies['sessionid']['httponly'])
        me = self.client.get('/api/auth/yo/')
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data['role'], 'miembro')

    def test_codigo_incorrecto_no_entra(self):
        self.entrar('ana', PASSWORD)
        response = self.client.post(
            '/api/auth/codigo/',
            {'codigo': '000000'},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get('/api/auth/yo/').status_code, 401)

    def test_mismo_error_si_el_usuario_no_existe(self):
        missing = self.entrar('nadie', PASSWORD)
        wrong = self.entrar('ana', 'otra-clave-distinta')
        self.assertEqual(missing.status_code, wrong.status_code)
        self.assertEqual(missing.data, wrong.data)

    def test_bloquea_tras_cinco_fallos(self):
        for _ in range(5):
            response = self.entrar('ana', 'clave-incorrecta')
            self.assertEqual(response.status_code, 400)
        locked = self.entrar('ana', PASSWORD)
        self.assertEqual(locked.status_code, 429)

    def test_sin_csrf_no_entra(self):
        response = self.client.post(
            '/api/auth/entrar/',
            {'username': 'ana', 'password': PASSWORD},
            format='json',
        )
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('CSRF', response.data['detail'])

    def test_otro_rol_no_entra_ni_lista(self):
        self.user.role = 'otro'
        self.user.save(update_fields=['role'])
        response = self.entrar('ana', PASSWORD)
        self.assertEqual(response.status_code, 400)
        client = APIClient()
        client.force_authenticate(self.user)
        listing = client.get('/api/asuntos/')
        self.assertEqual(listing.status_code, 403)

    def test_anonimo_no_ve_asuntos(self):
        response = APIClient().get('/api/asuntos/')
        self.assertEqual(response.status_code, 401)

    def test_la_primera_entrada_entrega_el_qr(self):
        self.user.totpdevice_set.all().delete()
        response = self.entrar('ana', PASSWORD)
        self.assertEqual(response.data['paso'], 'configurar')
        self.assertTrue(response.data['qr'].startswith('data:image/png;base64,'))
        self.assertGreater(len(response.data['secreto']), 8)
        device = self.user.totpdevice_set.get(confirmed=False)
        ok = self.client.post(
            '/api/auth/configurar/',
            {'codigo': codigo_actual(device)},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(device.__class__.objects.get(pk=device.pk).confirmed)


@override_settings(
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEBUG=False,
)
class InvitacionTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = persona('ana', 'ana@ejemplo.com', role=User.Role.ADMIN)
        self.entrar('ana', PASSWORD)
        self.client.post(
            '/api/auth/codigo/',
            {'codigo': codigo_actual(self.user.totpdevice_set.get())},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )

    def token(self):
        self.client.get('/api/auth/csrf/')
        return self.client.cookies['csrftoken'].value

    def entrar(self, username, password):
        return self.client.post(
            '/api/auth/entrar/',
            {'username': username, 'password': password},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )

    def invitar(self, email='luis@ejemplo.com'):
        return self.client.post(
            '/api/auth/invitar/',
            {'email': email, 'nombre': 'Luis'},
            format='json',
            HTTP_X_CSRFTOKEN=self.token(),
        )

    def enlace(self, index=0):
        body = mail.outbox[index].body
        return parse_qs(urlparse(re.search(r'https?://\S+', body).group(0)).query)['token'][0]

    def test_un_miembro_no_puede_invitar(self):
        miembro = persona('eva', 'eva@ejemplo.com')
        client = APIClient(enforce_csrf_checks=True)
        client.get('/api/auth/csrf/')
        csrf = client.cookies['csrftoken'].value
        client.post(
            '/api/auth/entrar/',
            {'username': 'eva', 'password': PASSWORD},
            format='json',
            HTTP_X_CSRFTOKEN=csrf,
        )
        client.post(
            '/api/auth/codigo/',
            {'codigo': codigo_actual(miembro.totpdevice_set.get())},
            format='json',
            HTTP_X_CSRFTOKEN=csrf,
        )
        response = client.post(
            '/api/auth/invitar/',
            {'email': 'luis@ejemplo.com', 'nombre': 'Luis'},
            format='json',
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 403)

    def test_el_enlace_sale_en_la_respuesta_y_en_el_correo(self):
        response = self.invitar()
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data['correo'])
        self.assertIn('24 horas', mail.outbox[0].body)
        self.assertNotIn('Tu usuario es', mail.outbox[0].body)
        token = self.enlace()
        self.assertIn(token, response.data['enlace'])
        self.assertNotEqual(Invitacion.objects.get().token_hash, token)
        self.assertEqual(len(Invitacion.objects.get().token_hash), 64)
        restante = Invitacion.objects.get().expira - timezone.now()
        self.assertGreater(restante, timedelta(hours=23))
        self.assertLess(restante, timedelta(hours=25))

    def test_el_enlace_viejo_muere_al_reinvitar(self):
        self.invitar()
        first = self.enlace(0)
        self.invitar()
        second = self.enlace(1)
        self.assertEqual(User.objects.filter(email='luis@ejemplo.com').count(), 1)
        guest = APIClient(enforce_csrf_checks=True)
        old = guest.get('/api/auth/activar/', {'token': first})
        self.assertEqual(old.status_code, 400)
        opened = guest.get('/api/auth/activar/', {'token': second})
        self.assertEqual(opened.status_code, 200)
        self.assertEqual(opened.data['nombre'], 'Luis')
        self.assertNotIn('qr', opened.data)
        reserved = guest.post(
            '/api/auth/activar/usuario/',
            {'token': second, 'username': 'luis'},
            format='json',
            HTTP_X_CSRFTOKEN=self._csrf(guest),
        )
        self.assertEqual(reserved.status_code, 200)
        self.assertTrue(reserved.data['qr'].startswith('data:image/png'))
        device = preparar(User.objects.get(email='luis@ejemplo.com'))
        activated = guest.post(
            '/api/auth/activar/',
            {
                'token': second,
                'username': 'luis',
                'password': 'clave-nueva-segura',
                'codigo': codigo_actual(device),
            },
            format='json',
            HTTP_X_CSRFTOKEN=self._csrf(guest),
        )
        self.assertEqual(activated.status_code, 200)
        self.assertEqual(activated.data['username'], 'luis')
        again = guest.post(
            '/api/auth/activar/',
            {
                'token': second,
                'username': 'luis',
                'password': 'clave-nueva-segura',
                'codigo': codigo_actual(device),
            },
            format='json',
            HTTP_X_CSRFTOKEN=self._csrf(guest),
        )
        self.assertEqual(again.status_code, 400)

    def test_rechaza_contrasena_corta(self):
        self.invitar()
        token = self.enlace()
        guest = APIClient(enforce_csrf_checks=True)
        guest.get('/api/auth/activar/', {'token': token})
        response = guest.post(
            '/api/auth/activar/',
            {'token': token, 'username': 'luis', 'password': 'corta', 'codigo': '000000'},
            format='json',
            HTTP_X_CSRFTOKEN=self._csrf(guest),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('password', response.data)

    def test_no_reserva_un_usuario_ajeno(self):
        persona('ocupado', 'otro@ejemplo.com')
        self.invitar()
        guest = APIClient(enforce_csrf_checks=True)
        response = guest.post(
            '/api/auth/activar/usuario/',
            {'token': self.enlace(), 'username': 'ocupado'},
            format='json',
            HTTP_X_CSRFTOKEN=self._csrf(guest),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('username', response.data)

    def _csrf(self, client):
        client.get('/api/auth/csrf/')
        return client.cookies['csrftoken'].value


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AdministracionTests(TestCase):
    def setUp(self):
        self.admin = persona('ana', 'ana@ejemplo.com', role=User.Role.ADMIN)
        self.luis = persona('luis', 'luis@ejemplo.com')
        self.client = APIClient()
        self.client.force_authenticate(self.admin)
        self.asunto = Asunto.objects.create(
            titulo='Marca',
            creado_por=self.luis,
            pos_x=20,
            pos_y=20,
            compartido=False,
        )
        self.asunto.personas.add(self.admin, self.luis)
        Mensaje.objects.create(asunto=self.asunto, autor=self.luis, cuerpo='hola')

    def test_un_miembro_no_administra(self):
        client = APIClient()
        client.force_authenticate(self.luis)
        self.assertEqual(client.get('/api/auth/cuentas/').status_code, 403)

    def test_lista_incluye_al_administrador_y_al_miembro(self):
        response = self.client.get('/api/auth/cuentas/')
        self.assertEqual(response.status_code, 200)
        nombres = {item['nombre'] for item in response.data['cuentas']}
        self.assertEqual(nombres, {'ana', 'luis'})

    def test_no_se_borra_al_administrador(self):
        response = self.client.delete(f'/api/auth/cuentas/{self.admin.id}/')
        self.assertEqual(response.status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.admin.id).exists())

    def test_borrar_deja_el_mensaje_y_lo_saca_del_proyecto(self):
        response = self.client.delete(f'/api/auth/cuentas/{self.luis.id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.luis.id).exists())
        mensaje = Mensaje.objects.get()
        self.assertIsNone(mensaje.autor_id)
        self.assertFalse(self.asunto.personas.filter(pk=self.luis.id).exists())
        detalle = self.client.get(f'/api/asuntos/{self.asunto.id}/')
        self.assertEqual(detalle.data['mensajes'][0]['autor']['nombre'], 'Persona eliminada')

    def test_quitar_acceso_cierra_la_cuenta_y_la_saca_del_mapa(self):
        response = self.client.post(
            f'/api/auth/cuentas/{self.luis.id}/acceso/',
            {'activo': False},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.luis.refresh_from_db()
        self.assertFalse(self.luis.is_active)
        self.assertFalse(self.asunto.personas.filter(pk=self.luis.id).exists())
        self.assertEqual(Mensaje.objects.get().autor_id, self.luis.id)

    def test_reiniciar_autenticador_borra_el_dispositivo(self):
        response = self.client.post(f'/api/auth/cuentas/{self.luis.id}/autenticador/', {}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['autenticador'])
        self.assertFalse(self.luis.totpdevice_set.exists())
