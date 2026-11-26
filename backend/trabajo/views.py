from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.views import APIView

from .archivos import TIPOS, validar_archivo
from .models import Archivo, Asunto, Correo, Mensaje
from .serializers import (
    ArchivoInboxSerializer,
    ArchivoSerializer,
    AsuntoCreateSerializer,
    AsuntoDetailSerializer,
    AsuntoSerializer,
    CorreoCreateSerializer,
    CorreoInboxSerializer,
    CorreoSerializer,
    MensajeCreateSerializer,
    MensajeSerializer,
)
from .services import asuntos_base, asuntos_detalle


class AsuntoViewSet(ViewSet):
    def list(self, request):
        queryset = asuntos_base(request.user)
        return Response(AsuntoSerializer(queryset, many=True, context={'request': request}).data)

    def retrieve(self, request, pk=None):
        asunto = get_object_or_404(asuntos_detalle(request.user), pk=pk)
        return Response(AsuntoDetailSerializer(asunto, context={'request': request}).data)

    def create(self, request):
        serializer = AsuntoCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        asunto = serializer.save()
        asunto = asuntos_detalle(request.user).get(pk=asunto.pk)
        return Response(
            AsuntoDetailSerializer(asunto, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    def mensajes(self, request, pk=None):
        asunto = get_object_or_404(asuntos_base(request.user), pk=pk)
        serializer = MensajeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mensaje = Mensaje.objects.create(
            asunto=asunto,
            autor=request.user,
            cuerpo=serializer.validated_data['cuerpo'],
        )
        asunto.save()
        return Response(
            MensajeSerializer(mensaje, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    def correos(self, request, pk=None):
        asunto = get_object_or_404(asuntos_base(request.user), pk=pk)
        serializer = CorreoCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        correo = Correo.objects.create(
            asunto=asunto,
            autor=request.user,
            titulo=serializer.validated_data['titulo'],
            cuerpo=serializer.validated_data['cuerpo'],
        )
        asunto.save()
        return Response(
            CorreoSerializer(correo, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    def archivos(self, request, pk=None):
        asunto = get_object_or_404(asuntos_base(request.user), pk=pk)
        upload = request.FILES.get('archivo')
        if upload is None:
            return Response({'archivo': 'Elige un archivo.'}, status=status.HTTP_400_BAD_REQUEST)
        nombre, extension = validar_archivo(upload)
        archivo = Archivo(
            asunto=asunto,
            subido_por=request.user,
            nombre=nombre,
            extension=extension,
            peso=upload.size,
        )
        archivo.archivo.save(nombre, upload, save=False)
        archivo.save()
        asunto.save()
        return Response(
            ArchivoSerializer(archivo, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    def destroy(self, request, pk=None):
        asunto = get_object_or_404(asuntos_base(request.user), pk=pk)
        for archivo in list(asunto.archivos.all()):
            if archivo.archivo.name:
                archivo.archivo.delete(save=False)
        asunto.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def nombre_persona(persona):
    return persona.nombre if persona is not None else 'Persona eliminada'


def recorte(texto):
    texto = ' '.join((texto or '').split())
    if len(texto) > 120:
        return texto[:119] + '…'
    return texto


class AvisosView(APIView):
    def get(self, request):
        user = request.user
        avisos = []
        mensajes = (
            Mensaje.objects.exclude(autor=user)
            .select_related('autor', 'asunto')
            .order_by('-creado', '-id')[:30]
        )
        for item in mensajes:
            avisos.append({
                'id': f'mensaje-{item.id}',
                'tipo': 'mensaje',
                'proyecto': item.asunto.titulo,
                'texto': f'{nombre_persona(item.autor)}: {recorte(item.cuerpo)}',
                'creado': item.creado,
            })
        correos = (
            Correo.objects.exclude(autor=user)
            .select_related('autor', 'asunto')
            .order_by('-creado', '-id')[:30]
        )
        for item in correos:
            avisos.append({
                'id': f'correo-{item.id}',
                'tipo': 'correo',
                'proyecto': item.asunto.titulo,
                'texto': f'{nombre_persona(item.autor)}: {recorte(item.titulo)}',
                'creado': item.creado,
            })
        archivos = (
            Archivo.objects.exclude(subido_por=user)
            .select_related('subido_por', 'asunto')
            .order_by('-creado', '-id')[:30]
        )
        for item in archivos:
            avisos.append({
                'id': f'archivo-{item.id}',
                'tipo': 'archivo',
                'proyecto': item.asunto.titulo,
                'texto': f'{nombre_persona(item.subido_por)} subió {recorte(item.nombre)}',
                'creado': item.creado,
            })
        proyectos = (
            Asunto.objects.exclude(creado_por=user)
            .select_related('creado_por')
            .order_by('-creado', '-id')[:20]
        )
        for item in proyectos:
            avisos.append({
                'id': f'proyecto-{item.id}',
                'tipo': 'proyecto',
                'proyecto': item.titulo,
                'texto': f'{nombre_persona(item.creado_por)} abrió {item.titulo}',
                'creado': item.creado,
            })
        avisos.sort(key=lambda row: row['creado'], reverse=True)
        for row in avisos:
            row['creado'] = row['creado'].isoformat()
        return Response({'avisos': avisos[:40]})


class CorreoList(APIView):
    def get(self, request):
        queryset = (
            Correo.objects.select_related('autor', 'asunto')
            .prefetch_related('leido_por')
            .order_by('-creado', '-id')
        )
        return Response(CorreoInboxSerializer(queryset, many=True, context={'request': request}).data)


class ArchivoList(APIView):
    def get(self, request):
        queryset = Archivo.objects.select_related('subido_por', 'asunto').order_by('-creado', '-id')
        return Response(ArchivoInboxSerializer(queryset, many=True, context={'request': request}).data)


class MarcarLeido(APIView):
    def post(self, request, pk):
        correo = get_object_or_404(Correo.objects.select_related('asunto'), pk=pk)
        correo.leido_por.add(request.user)
        pending = (
            Correo.objects.filter(asunto=correo.asunto)
            .exclude(autor=request.user)
            .exclude(leido_por=request.user)
            .exists()
        )
        return Response({'asunto': correo.asunto_id, 'sin_leer': pending, 'correo': correo.id})


class DescargarArchivo(APIView):
    def get(self, request, pk):
        archivo = get_object_or_404(Archivo, pk=pk)
        try:
            handle = archivo.archivo.open('rb')
        except FileNotFoundError as exc:
            raise Http404('Ese archivo ya no está.') from exc
        response = FileResponse(
            handle,
            as_attachment=True,
            filename=archivo.nombre,
            content_type=TIPOS.get(archivo.extension, 'application/octet-stream'),
        )
        response['X-Content-Type-Options'] = 'nosniff'
        response['Content-Security-Policy'] = "default-src 'none'; frame-ancestors 'none'"
        response['Cache-Control'] = 'private, no-store'
        response['Referrer-Policy'] = 'no-referrer'
        response['X-Download-Options'] = 'noopen'
        return response
