from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username, email, password=None, **extra):
        if not username:
            raise ValueError('El usuario es obligatorio.')
        if not email:
            raise ValueError('El correo es obligatorio.')
        username = username.strip().lower()
        email = self.normalize_email(email).strip().lower()
        user = self.model(username=username, email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('is_active', True)
        extra.setdefault('role', User.Role.ADMIN)
        if extra.get('is_staff') is not True:
            raise ValueError('Un superusuario tiene que tener is_staff.')
        if extra.get('is_superuser') is not True:
            raise ValueError('Un superusuario tiene que tener is_superuser.')
        return self.create_user(username, email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrador'
        MIEMBRO = 'miembro', 'Miembro'

    username = models.CharField('usuario', max_length=40, unique=True)
    email = models.EmailField('correo', unique=True)
    nombre = models.CharField('nombre', max_length=80)
    role = models.CharField(
        'rol',
        max_length=20,
        choices=Role.choices,
        default=Role.MIEMBRO,
    )

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'nombre']
    objects = UserManager()

    class Meta:
        verbose_name = 'persona'
        verbose_name_plural = 'personas'

    def __str__(self):
        return self.nombre or self.username


class Invitacion(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invitaciones')
    token_hash = models.CharField(max_length=64, unique=True)
    expira = models.DateTimeField()
    usado = models.DateTimeField(null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'invitación'
        verbose_name_plural = 'invitaciones'

    def __str__(self):
        return f'Invitación de {self.user.username}'
