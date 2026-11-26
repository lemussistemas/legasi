from rest_framework import serializers

from cuentas.lugar import ficha, mapa_activos
from cuentas.models import User

from .models import Archivo, Asunto, Correo, Mensaje
from .services import crear_asunto


class PersonaBreveSerializer(serializers.ModelSerializer):
    tono = serializers.SerializerMethodField()
    inicial = serializers.SerializerMethodField()
    x = serializers.SerializerMethodField()
    y = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'nombre', 'tono', 'inicial', 'x', 'y')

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


class AsuntoMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asunto
        fields = ('id', 'titulo')


AUSENTE = {
    'id': None,
    'nombre': 'Persona eliminada',
    'tono': 'n',
    'inicial': '·',
    'x': 50.0,
    'y': 46.0,
}


def representar_persona(persona, context):
    if persona is None:
        return AUSENTE
    return PersonaBreveSerializer(persona, context=context).data


class MensajeSerializer(serializers.ModelSerializer):
    autor = serializers.SerializerMethodField()

    def get_autor(self, obj):
        return representar_persona(obj.autor, self.context)

    class Meta:
        model = Mensaje
        fields = ('id', 'cuerpo', 'creado', 'autor')


class CorreoSerializer(serializers.ModelSerializer):
    autor = serializers.SerializerMethodField()

    def get_autor(self, obj):
        return representar_persona(obj.autor, self.context)
    leido = serializers.SerializerMethodField()

    class Meta:
        model = Correo
        fields = ('id', 'titulo', 'cuerpo', 'creado', 'autor', 'leido')

    def get_leido(self, obj):
        user = self.context['request'].user
        if obj.autor_id == user.id:
            return True
        return any(reader.id == user.id for reader in obj.leido_por.all())


class CorreoInboxSerializer(CorreoSerializer):
    asunto = AsuntoMiniSerializer(read_only=True)

    class Meta(CorreoSerializer.Meta):
        fields = CorreoSerializer.Meta.fields + ('asunto',)


class ArchivoSerializer(serializers.ModelSerializer):
    autor = serializers.SerializerMethodField()

    def get_autor(self, obj):
        return representar_persona(obj.subido_por, self.context)

    descarga = serializers.SerializerMethodField()

    class Meta:
        model = Archivo
        fields = ('id', 'nombre', 'peso', 'creado', 'autor', 'descarga')

    def get_descarga(self, obj):
        return f'/api/archivos/{obj.id}/'


class ArchivoInboxSerializer(ArchivoSerializer):
    asunto = AsuntoMiniSerializer(read_only=True)

    class Meta(ArchivoSerializer.Meta):
        fields = ArchivoSerializer.Meta.fields + ('asunto',)


class AsuntoSerializer(serializers.ModelSerializer):
    lleva = PersonaBreveSerializer(read_only=True)
    personas = PersonaBreveSerializer(many=True, read_only=True)
    creado_por = PersonaBreveSerializer(read_only=True)
    x = serializers.SerializerMethodField()
    y = serializers.SerializerMethodField()
    tamano = serializers.SerializerMethodField()
    sin_leer = serializers.BooleanField(read_only=True)

    class Meta:
        model = Asunto
        fields = (
            'id',
            'titulo',
            'descripcion',
            'para_quien',
            'resultado',
            'para_cuando',
            'compartido',
            'lleva',
            'personas',
            'creado_por',
            'x',
            'y',
            'tamano',
            'sin_leer',
            'actualizado',
        )

    def get_x(self, obj):
        return round(obj.pos_x, 2)

    def get_y(self, obj):
        return round(obj.pos_y, 2)

    def get_tamano(self, obj):
        activity = (obj.n_mensajes or 0) + (obj.n_correos or 0) + (obj.n_archivos or 0)
        size = 10 + min(8, int(activity))
        if obj.compartido:
            size += 2
        return size


class AsuntoDetailSerializer(AsuntoSerializer):
    mensajes = MensajeSerializer(many=True, read_only=True)
    correos = CorreoSerializer(many=True, read_only=True)
    archivos = ArchivoSerializer(many=True, read_only=True)

    class Meta(AsuntoSerializer.Meta):
        fields = AsuntoSerializer.Meta.fields + ('mensajes', 'correos', 'archivos')


class AsuntoCreateSerializer(serializers.Serializer):
    titulo = serializers.CharField(max_length=80, trim_whitespace=True)
    descripcion = serializers.CharField(max_length=800, trim_whitespace=True)
    para_quien = serializers.CharField(max_length=120, trim_whitespace=True, required=False, allow_blank=True)
    resultado = serializers.CharField(max_length=200, trim_whitespace=True, required=False, allow_blank=True)
    para_cuando = serializers.DateField(required=False, allow_null=True)
    lleva = serializers.IntegerField(required=False, allow_null=True)
    personas = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        max_length=80,
    )

    def validate_titulo(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Escribe un título.')
        return value

    def validate_descripcion(self, value):
        value = value.strip()
        if len(value) < 8:
            raise serializers.ValidationError('Cuenta de qué se trata, aunque sea en una frase.')
        return value

    def create(self, validated):
        return crear_asunto(
            titulo=validated['titulo'],
            descripcion=validated['descripcion'],
            para_quien=validated.get('para_quien') or '',
            resultado=validated.get('resultado') or '',
            para_cuando=validated.get('para_cuando'),
            lleva_id=validated.get('lleva'),
            personas_ids=validated.get('personas') or [],
            creador=self.context['request'].user,
        )


class MensajeCreateSerializer(serializers.Serializer):
    cuerpo = serializers.CharField(max_length=4000, trim_whitespace=True)

    def validate_cuerpo(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Escribe un mensaje.')
        return value


class CorreoCreateSerializer(serializers.Serializer):
    titulo = serializers.CharField(max_length=140, trim_whitespace=True)
    cuerpo = serializers.CharField(max_length=8000, trim_whitespace=True)

    def validate_titulo(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Escribe el título del correo.')
        return value

    def validate_cuerpo(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Escribe el correo.')
        return value
