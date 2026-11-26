import secrets
from datetime import timedelta
from smtplib import SMTPException
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.middleware.csrf import rotate_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django_otp import login as otp_login
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .administrar import (
    cerrar_sesiones,
    cuentas_visibles,
    devolver_acceso,
    ficha_cuenta,
    quitar_acceso,
    reiniciar_autenticador,
)
from .lockout import blocked, clear_failure, record_failure
from .models import Invitacion, User
from .otp import borrar, dispositivo, paquete, preparar
from .permissions import IsAdmin
from .serializers import (
    ActivarSerializer,
    CodigoSerializer,
    EntrarSerializer,
    InvitarSerializer,
    PersonaSerializer,
    ReservarSerializer,
)
from .throttles import InviteRateThrottle, LoginRateThrottle
from .tokens import hash_token

GENERIC = 'Usuario o contraseña incorrectos.'
LOCKED = 'Demasiados intentos. Espera quince minutos.'
BAD_CODE = 'El código no coincide.'
BAD_LINK = 'El enlace no sirve o ya se usó. Pide otra invitación.'
EXPIRED = 'La espera terminó. Vuelve a escribir usuario y contraseña.'
PREAUTH_SECONDS = 5 * 60
INVITE_HOURS = 24


def enforce_csrf(request):
    try:
        SessionAuthentication().enforce_csrf(request)
    except PermissionDenied:
        return Response(
            {'detail': 'La sesión de seguridad caducó. Recarga la página.'},
            status=403,
        )
    return None


def burn_time(password):
    User().set_password(password)


def reject_login(request, username):
    record_failure(request, username)
    return Response({'detail': GENERIC}, status=400)


def build_link(raw):
    return f'{settings.APP_ORIGIN}/activar?{urlencode({"token": raw})}'


def enviar_invitacion(user, link):
    send_mail(
        subject='Acceso al espacio de trabajo',
        message=(
            f'Hola {user.nombre},\n\n'
            'Abre este enlace para elegir tu usuario y tu contraseña, y para escanear '
            'el código del autenticador. Caduca en 24 horas y solo funciona una vez.\n\n'
            f'{link}\n\n'
            'Si no esperabas esto, ignora el mensaje.\n'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def correo_configurado():
    return not settings.EMAIL_BACKEND.endswith('console.EmailBackend')


def usuario_reserva():
    for _ in range(8):
        candidate = 'p' + secrets.token_hex(6)
        if not User.objects.filter(username=candidate).exists():
            return candidate
    raise IntegrityError


def tomar_usuario(user, username):
    if User.objects.filter(username=username).exclude(pk=user.pk).exists():
        return False
    if user.username != username:
        user.username = username
        user.save(update_fields=['username'])
    return True


def marcar_pendiente(request, user):
    request.session['preauth_uid'] = user.pk
    request.session['preauth_exp'] = (timezone.now() + timedelta(seconds=PREAUTH_SECONDS)).timestamp()


def usuario_pendiente(request):
    uid = request.session.get('preauth_uid')
    exp = request.session.get('preauth_exp') or 0
    if not uid or float(exp) < timezone.now().timestamp():
        return None
    user = User.objects.filter(pk=uid, is_active=True).first()
    if user is None or user.role not in {User.Role.ADMIN, User.Role.MIEMBRO}:
        return None
    return user


def abrir_sesion(request, user, device):
    request.session.pop('preauth_uid', None)
    request.session.pop('preauth_exp', None)
    request.session.set_expiry(None)
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    otp_login(request, device)
    rotate_token(request)
    clear_failure(request, user.username)


def invita_valida(raw):
    invite = (
        Invitacion.objects.select_related('user')
        .filter(token_hash=hash_token(raw))
        .first()
    )
    if (
        invite is None
        or invite.usado
        or invite.expira <= timezone.now()
        or invite.user.role != User.Role.MIEMBRO
    ):
        return None
    return invite


@method_decorator(ensure_csrf_cookie, name='dispatch')
class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({'ok': True})


class EntrarView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        denied = enforce_csrf(request)
        if denied:
            return denied
        serializer = EntrarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        if blocked(request, username):
            return Response({'detail': LOCKED}, status=429)
        user = User.objects.filter(username=username).first()
        if user is None:
            burn_time(password)
            return reject_login(request, username)
        if (
            user.role not in {User.Role.ADMIN, User.Role.MIEMBRO}
            or not user.is_active
            or not user.has_usable_password()
        ):
            user.check_password(password)
            return reject_login(request, username)
        auth_user = authenticate(request, username=username, password=password)
        if auth_user is None:
            return reject_login(request, username)
        marcar_pendiente(request, auth_user)
        if dispositivo(auth_user, True) is None:
            device = preparar(auth_user)
            return Response({'paso': 'configurar', **paquete(device)})
        return Response({'paso': 'codigo'})


class CodigoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        return confirmar(request, configurar=False)


class ConfigurarView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        return confirmar(request, configurar=True)


def confirmar(request, configurar):
    denied = enforce_csrf(request)
    if denied:
        return denied
    serializer = CodigoSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = usuario_pendiente(request)
    if user is None:
        return Response({'detail': EXPIRED}, status=400)
    if blocked(request, user.username):
        return Response({'detail': LOCKED}, status=429)
    confirmado = dispositivo(user, True)
    if configurar:
        if confirmado is not None:
            return Response({'detail': EXPIRED}, status=400)
        device = dispositivo(user, False)
    else:
        device = confirmado
    if device is None:
        return Response({'detail': EXPIRED}, status=400)
    if not device.verify_token(serializer.validated_data['codigo']):
        record_failure(request, user.username)
        return Response({'detail': BAD_CODE}, status=400)
    if configurar:
        device.confirmed = True
        device.save(update_fields=['confirmed'])
    abrir_sesion(request, user, device)
    return Response(PersonaSerializer(user).data)


class SalirView(APIView):
    def post(self, request):
        logout(request)
        rotate_token(request)
        return Response({'ok': True})


class YoView(APIView):
    def get(self, request):
        return Response(PersonaSerializer(request.user).data)


class PersonasView(APIView):
    def get(self, request):
        activos = User.objects.filter(
            role__in=[User.Role.ADMIN, User.Role.MIEMBRO],
            is_active=True,
        ).order_by('id')
        return Response({'personas': PersonaSerializer(activos, many=True).data})


class InvitarView(APIView):
    permission_classes = [IsAdmin]
    throttle_classes = [InviteRateThrottle]

    def post(self, request):
        serializer = InvitarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        nombre = serializer.validated_data['nombre']
        try:
            with transaction.atomic():
                user = User.objects.filter(email=email).first()
                if user and user.is_active and user.has_usable_password():
                    return Response({'detail': 'Esa persona ya tiene acceso.'}, status=400)
                if user and user.role == User.Role.ADMIN:
                    return Response({'detail': 'Esa persona ya tiene acceso.'}, status=400)
                if user is None:
                    user = User(
                        username=usuario_reserva(),
                        email=email,
                        nombre=nombre,
                        role=User.Role.MIEMBRO,
                        is_active=False,
                    )
                    user.set_unusable_password()
                    user.save()
                else:
                    user.nombre = nombre
                    user.role = User.Role.MIEMBRO
                    user.is_active = False
                    user.set_unusable_password()
                    user.save()
                borrar(user)
                user.invitaciones.filter(usado__isnull=True).delete()
                raw = secrets.token_urlsafe(32)
                Invitacion.objects.create(
                    user=user,
                    token_hash=hash_token(raw),
                    expira=timezone.now() + timedelta(hours=INVITE_HOURS),
                )
                link = build_link(raw)
        except IntegrityError:
            return Response({'detail': 'Ese correo ya existe.'}, status=400)
        enviado = False
        if correo_configurado():
            try:
                enviar_invitacion(user, link)
                enviado = True
            except (OSError, SMTPException):
                enviado = False
        if enviado:
            detail = 'Invitación enviada por correo. También puedes copiar el enlace.'
        else:
            detail = 'Enlace listo. Cópialo y mándalo. El correo del sistema todavía no está conectado.'
        return Response({'detail': detail, 'enlace': link, 'correo': enviado}, status=201)


class ActivarView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]

    def get(self, request):
        invite = invita_valida(request.query_params.get('token', ''))
        if invite is None:
            return Response({'detail': BAD_LINK}, status=400)
        return Response({'nombre': invite.user.nombre})

    def post(self, request):
        denied = enforce_csrf(request)
        if denied:
            return denied
        serializer = ActivarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invite = invita_valida(serializer.validated_data['token'])
        if invite is None:
            return Response({'detail': BAD_LINK}, status=400)
        user = invite.user
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            return Response({'password': list(exc.messages)}, status=400)
        try:
            if not tomar_usuario(user, username):
                return Response({'username': ['Ese usuario ya existe.']}, status=400)
        except IntegrityError:
            return Response({'username': ['Ese usuario ya existe.']}, status=400)
        device = preparar(user)
        if not device.verify_token(serializer.validated_data['codigo']):
            return Response({'detail': BAD_CODE}, status=400)
        with transaction.atomic():
            user.set_password(password)
            user.is_active = True
            user.save()
            device.confirmed = True
            device.save(update_fields=['confirmed'])
            invite.usado = timezone.now()
            invite.save(update_fields=['usado'])
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        otp_login(request, device)
        rotate_token(request)
        return Response(PersonaSerializer(user).data)


class ReservarUsuarioView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [SessionAuthentication]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        denied = enforce_csrf(request)
        if denied:
            return denied
        serializer = ReservarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invite = invita_valida(serializer.validated_data['token'])
        if invite is None:
            return Response({'detail': BAD_LINK}, status=400)
        user = invite.user
        try:
            if not tomar_usuario(user, serializer.validated_data['username']):
                return Response({'username': ['Ese usuario ya existe.']}, status=400)
        except IntegrityError:
            return Response({'username': ['Ese usuario ya existe.']}, status=400)
        return Response({'nombre': user.nombre, 'username': user.username, **paquete(preparar(user))})


def cuenta_o_404(pk):
    user = cuentas_visibles().filter(pk=pk).first()
    if user is None:
        return None
    return user


class CuentasView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        cuentas = [ficha_cuenta(user, request.user) for user in cuentas_visibles()]
        return Response({'cuentas': cuentas})


class CuentaDetalleView(APIView):
    permission_classes = [IsAdmin]

    def delete(self, request, pk):
        user = cuenta_o_404(pk)
        if user is None:
            return Response({'detail': 'Esa persona no está.'}, status=404)
        if user.pk == request.user.pk or user.role == User.Role.ADMIN:
            return Response({'detail': 'La cuenta de administración no se borra.'}, status=400)
        cerrar_sesiones(user)
        user.delete()
        return Response(status=204)


class CuentaAccesoView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        user = cuenta_o_404(pk)
        if user is None:
            return Response({'detail': 'Esa persona no está.'}, status=404)
        if user.pk == request.user.pk or user.role == User.Role.ADMIN:
            return Response({'detail': 'No puedes cambiar el acceso del administrador.'}, status=400)
        activo = request.data.get('activo')
        if activo is True:
            if not user.has_usable_password():
                return Response(
                    {'detail': 'Todavía no eligió contraseña. Envíale otra invitación.'},
                    status=400,
                )
            devolver_acceso(user)
        elif activo is False:
            quitar_acceso(user)
        else:
            return Response({'detail': 'Indica si el acceso queda activo.'}, status=400)
        return Response(ficha_cuenta(user, request.user))


class CuentaAutenticadorView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        user = cuenta_o_404(pk)
        if user is None:
            return Response({'detail': 'Esa persona no está.'}, status=404)
        if user.pk == request.user.pk:
            return Response({'detail': 'No reinicies tu propio autenticador desde aquí.'}, status=400)
        reiniciar_autenticador(user)
        return Response(ficha_cuenta(user, request.user))
