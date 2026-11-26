import uuid
from pathlib import Path

from django.conf import settings
from django.db import models


def ruta_archivo(instance, filename):
    return f'asuntos/{instance.asunto_id}/{uuid.uuid4().hex}{instance.extension}'


class Asunto(models.Model):
    titulo = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True, default='')
    para_quien = models.CharField(max_length=120, blank=True, default='')
    resultado = models.CharField(max_length=200, blank=True, default='')
    para_cuando = models.DateField(null=True, blank=True)
    compartido = models.BooleanField(default=False)
    lleva = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='asuntos_a_cargo',
    )
    personas = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='asuntos')
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='asuntos_creados',
    )
    pos_x = models.FloatField()
    pos_y = models.FloatField()
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-actualizado', '-id']
        verbose_name = 'asunto'
        verbose_name_plural = 'asuntos'

    def __str__(self):
        return self.titulo


class Mensaje(models.Model):
    asunto = models.ForeignKey(Asunto, on_delete=models.CASCADE, related_name='mensajes')
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='mensajes',
    )
    cuerpo = models.TextField()
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['creado', 'id']


class Correo(models.Model):
    asunto = models.ForeignKey(Asunto, on_delete=models.CASCADE, related_name='correos')
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='correos_enviados',
    )
    titulo = models.CharField(max_length=140)
    cuerpo = models.TextField()
    leido_por = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='correos_leidos',
    )
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado', '-id']


class Archivo(models.Model):
    asunto = models.ForeignKey(Asunto, on_delete=models.CASCADE, related_name='archivos')
    subido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='archivos',
    )
    archivo = models.FileField(upload_to=ruta_archivo)
    nombre = models.CharField(max_length=180)
    extension = models.CharField(max_length=8)
    peso = models.PositiveIntegerField()
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado', '-id']

    @property
    def sufijo(self):
        return Path(self.archivo.name).suffix.lower()
