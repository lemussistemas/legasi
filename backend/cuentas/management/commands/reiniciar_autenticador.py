from django.core.management.base import BaseCommand, CommandError

from cuentas.models import User
from cuentas.otp import borrar


class Command(BaseCommand):
    help = 'Borra el autenticador de una persona. La próxima entrada le pide escanear uno nuevo.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)

    def handle(self, *args, **options):
        username = options['username'].strip().lower()
        user = User.objects.filter(username=username).first()
        if user is None:
            raise CommandError('Ese usuario no existe.')
        borrar(user)
        self.stdout.write(self.style.SUCCESS(f'Listo. {user.username} conecta un autenticador nuevo al entrar.'))
