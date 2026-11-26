import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from cuentas.models import User
from trabajo.models import Archivo

PASSWORD = 'una-clave-larga'


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TrabajoTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.ana = User.objects.create_user(
            username='ana',
            email='ana@ejemplo.com',
            password=PASSWORD,
            nombre='Ana',
            role=User.Role.MIEMBRO,
        )
        self.luis = User.objects.create_user(
            username='luis',
            email='luis@ejemplo.com',
            password=PASSWORD,
            nombre='Luis',
            role=User.Role.MIEMBRO,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.ana)

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_crear_asunto_no_acepta_posicion_del_cliente(self):
        response = self.client.post(
            '/api/asuntos/',
            {
                'titulo': 'Contrato social',
                'descripcion': 'El acuerdo con el que arranca la empresa.',
                'para_quien': 'Los socios',
                'resultado': 'Un acuerdo firmado.',
                'para_cuando': '2026-12-15',
                'lleva': None,
                'x': 1,
                'pos_x': 1,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.data['x'], 1)
        self.assertGreaterEqual(response.data['x'], 8)
        self.assertLessEqual(response.data['x'], 92)
        self.assertTrue(response.data['compartido'])
        self.assertEqual(response.data['para_quien'], 'Los socios')
        self.assertEqual(response.data['para_cuando'], '2026-12-15')

    def test_conteos_y_correo_sin_leer(self):
        created = self.client.post(
            '/api/asuntos/',
            {'titulo': 'Marca', 'descripcion': 'El nombre con el que nos van a reconocer.', 'lleva': self.ana.id},
            format='json',
        )
        pk = created.data['id']
        self.client.post(f'/api/asuntos/{pk}/mensajes/', {'cuerpo': 'Uno'}, format='json')
        self.client.post(f'/api/asuntos/{pk}/mensajes/', {'cuerpo': 'Dos'}, format='json')
        self.client.post(
            f'/api/asuntos/{pk}/correos/',
            {'titulo': 'Nombre', 'cuerpo': 'Tres caminos.'},
            format='json',
        )
        note = SimpleUploadedFile('nota.txt', b'hola equipo', content_type='text/plain')
        other = SimpleUploadedFile('otro.txt', b'mas', content_type='text/plain')
        self.client.post(f'/api/asuntos/{pk}/archivos/', {'archivo': note}, format='multipart')
        uploaded = self.client.post(f'/api/asuntos/{pk}/archivos/', {'archivo': other}, format='multipart')
        listing = self.client.get('/api/asuntos/')
        asunto = listing.data[0]
        self.assertEqual(asunto['tamano'], 15)
        self.assertFalse(asunto['sin_leer'])
        luis = APIClient()
        luis.force_authenticate(self.luis)
        foreign = luis.get('/api/asuntos/').data[0]
        self.assertTrue(foreign['sin_leer'])
        correo_id = luis.get('/api/correos/').data[0]['id']
        marked = luis.post(f'/api/correos/{correo_id}/leido/', {}, format='json')
        self.assertFalse(marked.data['sin_leer'])
        stored = Archivo.objects.get(nombre='otro.txt')
        self.assertNotIn('otro', stored.archivo.name)
        self.assertTrue(stored.archivo.name.endswith('.txt'))
        download = self.client.get(uploaded.data['descarga'])
        self.assertEqual(download.status_code, 200)
        self.assertIn('attachment', download['Content-Disposition'])
        self.assertEqual(download['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(b''.join(download.streaming_content), b'mas')
        anon = APIClient().get(uploaded.data['descarga'])
        self.assertEqual(anon.status_code, 401)

    def test_rechaza_html(self):
        created = self.client.post(
            '/api/asuntos/',
            {'titulo': 'Sitio', 'descripcion': 'La página donde se explica el trabajo.', 'lleva': self.ana.id},
            format='json',
        )
        bad = SimpleUploadedFile('pagina.html', b'<script>x</script>', content_type='text/html')
        response = self.client.post(
            f"/api/asuntos/{created.data['id']}/archivos/",
            {'archivo': bad},
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Archivo.objects.count(), 0)

    def test_borrar_proyecto_quita_conversacion_y_archivo(self):
        created = self.client.post(
            '/api/asuntos/',
            {'titulo': 'Cerrar', 'descripcion': 'Un proyecto que se va a borrar.', 'lleva': self.ana.id},
            format='json',
        )
        pk = created.data['id']
        self.client.post(f'/api/asuntos/{pk}/mensajes/', {'cuerpo': 'adiós'}, format='json')
        note = SimpleUploadedFile('nota.txt', b'hola', content_type='text/plain')
        self.client.post(f'/api/asuntos/{pk}/archivos/', {'archivo': note}, format='multipart')
        deleted = self.client.delete(f'/api/asuntos/{pk}/')
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get('/api/asuntos/').data, [])
        self.assertEqual(Archivo.objects.count(), 0)

    def test_avisos_de_lo_que_hace_otra_persona(self):
        created = self.client.post(
            '/api/asuntos/',
            {'titulo': 'Marca', 'descripcion': 'El nombre con el que nos van a reconocer.', 'lleva': self.ana.id},
            format='json',
        )
        pk = created.data['id']
        self.client.post(f'/api/asuntos/{pk}/mensajes/', {'cuerpo': 'hola luis'}, format='json')
        self.client.post(
            f'/api/asuntos/{pk}/correos/',
            {'titulo': 'Decisión', 'cuerpo': 'Quedó así.'},
            format='json',
        )
        luis = APIClient()
        luis.force_authenticate(self.luis)
        avisos = luis.get('/api/avisos/').data['avisos']
        tipos = {item['tipo'] for item in avisos}
        self.assertIn('mensaje', tipos)
        self.assertIn('correo', tipos)
        self.assertIn('proyecto', tipos)
        propios = self.client.get('/api/avisos/').data['avisos']
        self.assertEqual(propios, [])
