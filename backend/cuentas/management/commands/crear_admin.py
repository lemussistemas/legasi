import getpass
import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from cuentas.models import User


class Command(BaseCommand):
    help = 'Crea el administrador. La contraseña se escribe en esta terminal y no queda en el comando.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--email', required=True)
        parser.add_argument('--nombre', required=True)

    def handle(self, *args, **options):
        username = options['username'].strip().lower()
        email = options['email'].strip().lower()
        nombre = options['nombre'].strip()
        if len(nombre) < 2:
            raise CommandError('Escribe el nombre.')
        if User.objects.filter(role=User.Role.ADMIN).exists():
            raise CommandError('Ya existe un administrador.')
        if User.objects.filter(username=username).exists():
            raise CommandError('Ese usuario ya existe.')
        if User.objects.filter(email=email).exists():
            raise CommandError('Ese correo ya existe.')
        password = os.environ.get('ADMIN_PASSWORD')
        if password:
            again = password
        else:
            password = getpass.getpass('Contraseña (mínimo 12): ')
            again = getpass.getpass('Repite la contraseña: ')
        if password != again:
            raise CommandError('Las contraseñas no coinciden.')
        user = User(
            username=username,
            email=email,
            nombre=nombre,
            role=User.Role.ADMIN,
            is_active=True,
        )
        try:
            validate_password(password, user)
        except ValidationError as exc:
            raise CommandError(' '.join(exc.messages)) from exc
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS(f'Lista la cuenta de {user.username}.'))
        self.stdout.write('Al entrar por primera vez, la página muestra el código QR del autenticador.')
