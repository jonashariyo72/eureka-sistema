import hashlib
import hmac
import io
import time
from datetime import datetime
import qrcode
from django.conf import settings
from django.db import IntegrityError
from django.urls import reverse
from django.utils import timezone

from .models import Asistencia, Inscripcion, SesionClase

INTERVALO = 30  # segundos que dura cada QR


def _ventana(momento):
    return int(momento // INTERVALO)


def _firma(sesion_pk, ventana):
    mensaje = f'{sesion_pk}:{ventana}'.encode()
    return hmac.new(settings.SECRET_KEY.encode(), mensaje, hashlib.sha256).hexdigest()[:16]


def token_qr(sesion, momento=None):
    ventana = _ventana(momento or time.time())
    return f'{sesion.pk}.{ventana}.{_firma(sesion.pk, ventana)}'


def _leer_token(token):
    """Devuelve (sesion_pk, ventana) si el formato y la firma son válidos."""
    try:
        sesion_pk, ventana, firma = token.split('.')
        sesion_pk, ventana = int(sesion_pk), int(ventana)
    except (ValueError, AttributeError):
        return None
    if not hmac.compare_digest(firma, _firma(sesion_pk, ventana)):
        return None
    return sesion_pk, ventana


def url_asistencia(sesion):
    """URL que codifica el QR: incluye el token de la ventana actual."""
    base = settings.SITE_URL.rstrip('/')
    return base + reverse('cursos:asistencia_qr', args=[token_qr(sesion)])


def png_qr(contenido):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    qr.add_data(contenido)
    qr.make(fit=True)
    buffer = io.BytesIO()
    qr.make_image(fill_color='black', back_color='white').save(buffer, format='PNG')
    return buffer.getvalue()


def _resultado(estado, titulo, detalle=''):
    return {'estado': estado, 'titulo': titulo, 'detalle': detalle}


def _dentro_de_horario(sesion, ahora):
    inicio = timezone.make_aware(datetime.combine(sesion.fecha, sesion.hora_inicio))
    fin = timezone.make_aware(datetime.combine(sesion.fecha, sesion.hora_fin))
    return inicio <= ahora <= fin


def registrar_asistencia(alumno, token):
    datos = _leer_token(token)
    if datos is None:
        return _resultado('error', 'QR inválido', 'Escaneá el código que está en pantalla en el aula.')
    sesion_pk, ventana = datos

    sesion = (SesionClase.objects
              .select_related('comision__curso', 'comision__periodo')
              .filter(pk=sesion_pk, activa=True)
              .first())
    if sesion is None:
        return _resultado('error', 'Clase no disponible', 'Esta clase no está habilitada para registrar asistencia.')

    ahora = timezone.now()
    # Se aceptan la ventana actual y la anterior, para no fallar justo en el cambio
    diferencia = _ventana(ahora.timestamp()) - ventana
    if not 0 <= diferencia <= 1:
        return _resultado('error', 'El QR venció', 'Escaneá el código que se muestra en este momento en pantalla.')

    if not _dentro_de_horario(sesion, ahora):
        return _resultado(
            'error', 'Fuera de horario',
            f'La clase es de {sesion.hora_inicio:%H:%M} a {sesion.hora_fin:%H:%M} hs.',
        )

    comision = sesion.comision
    estados = set(Inscripcion.objects.filter(alumno=alumno, comision=comision)
                  .values_list('estado', flat=True))

    if Inscripcion.Estado.CONFIRMADA not in estados:
        if Inscripcion.Estado.RESERVADA in estados:
            return _resultado(
                'error', 'Pago pendiente',
                'Tu lugar todavía no está confirmado. Completá el pago de la matrícula para registrar asistencia.',
            )
        if Inscripcion.Estado.ESPERA in estados:
            return _resultado(
                'error', 'Estás en lista de espera',
                'Todavía no tenés lugar confirmado en esta comisión.',
            )
        return _resultado('error', 'No estás anotado en esta clase', 'No tenés una inscripción confirmada en esta comisión.')

    try:
        Asistencia.objects.create(sesion=sesion, alumno=alumno, metodo=Asistencia.Metodo.QR)
    except IntegrityError:
        return _resultado('ya_registrado', 'Ya registraste tu asistencia', 'Tu presencia en esta clase ya quedó registrada.')

    return _resultado('ok', '¡Asistencia registrada!', f'{comision.curso.nombre} · {comision.periodo.nombre}')