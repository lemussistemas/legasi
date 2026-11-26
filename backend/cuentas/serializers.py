import re

from rest_framework import serializers

from .lugar import ficha, mapa_activos
from .models import User

USUARIO = re.compile(r'^[a-z][a-z0-9._-]{1,31}$')


def usuario_valido(value):
    value = value.strip().lower()
    if not USUARIO.match(value):
        raise serializers.ValidationError(
            'Usa letras minúsculas, números o punto, y empieza con una letra.'
        )
    return value


class PersonaSerializer(serializers.ModelSerializer):
    tono = serializers.SerializerMethodField()
    inicial = serializers.SerializerMethodField()
    x = serializers.SerializerMethodField()
    y = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'nombre', 'role', 'tono', 'inicial', 'x', 'y')

    def _ficha(self, obj):
        if '_mapa' not in self.context:
            self.context['_mapa'] = mapa_activos()
        return ficha(self.context['_mapa'], obj.id)

    def get_tono(self, obj):
        return self._ficha(obj)['tono']

    def get_inicial(self, obj):
        return self._ficha(obj)['inicial']

    def get_x(self, obj):
        return self._ficha(obj)['x']

    def get_y(self, obj):
        return self._ficha(obj)['y']


class EntrarSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=40,
        trim_whitespace=True,
        error_messages={'required': 'Escribe el usuario.', 'blank': 'Escribe el usuario.'},
    )
    password = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        write_only=True,
        error_messages={'required': 'Escribe la contraseña.', 'blank': 'Escribe la contraseña.'},
    )

    def validate_username(self, value):
        return value.strip().lower()


class CodigoSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=12, trim_whitespace=True)

    def validate_codigo(self, value):
        value = value.strip().replace(' ', '')
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError('El código tiene seis dígitos.')
        return value


class InvitarSerializer(serializers.Serializer):
    email = serializers.EmailField(
        error_messages={'invalid': 'Introduce un correo válido.', 'required': 'Escribe el correo.'}
    )
    nombre = serializers.CharField(max_length=80, trim_whitespace=True)

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('Escribe el nombre.')
        return value

    def validate_email(self, value):
        return value.strip().lower()


class ReservarSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=200, trim_whitespace=True)
    username = serializers.CharField(max_length=40, trim_whitespace=True)

    def validate_username(self, value):
        return usuario_valido(value)


class ActivarSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=200, trim_whitespace=True)
    username = serializers.CharField(max_length=40, trim_whitespace=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    codigo = serializers.CharField(max_length=12, trim_whitespace=True)

    def validate_username(self, value):
        return usuario_valido(value)

    def validate_codigo(self, value):
        value = value.strip().replace(' ', '')
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError('El código tiene seis dígitos.')
        return value
