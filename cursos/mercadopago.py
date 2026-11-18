import json
import logging
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import mercadopago
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .inscripcion import confirmar_reserva_pagada
from .models import Pago, ReservaCupo

logger = logging.getLogger(__name__)


def _sdk():
    return mercadopago.SDK(settings.MP_ACCESS_TOKEN)


def crear_preferencia(reserva):
    """Crea un checkout ligado a una reserva privada y temporal."""
    base = settings.SITE_URL.rstrip('/')
    retorno = f'{base}{reverse("cursos:pago_retorno")}'

    datos = {
        'items': [{
            'title': f'Matrícula · {reserva.comision.curso.nombre}',
            'quantity': 1,
            'unit_price': float(reserva.monto),
            'currency_id': 'ARS',
        }],
        'external_reference': str(reserva.token),
        'back_urls': {
            'success': retorno,
            'pending': retorno,
            'failure': retorno,
        },
    }

# Si hay un email de prueba configurado (en desarrollo), usamos ese para que MP permita tarjetas de prueba.
# Si hay un email de prueba configurado (en desarrollo), usamos ese para que MP permita tarjetas de prueba.
    if getattr(settings, 'MP_EMAIL_PRUEBA', ''):
        datos['payer'] = {
            'email': settings.MP_EMAIL_PRUEBA,
        }
    elif not settings.DEBUG:
        datos['payer'] = {
            'email': reserva.alumno.email,
            'name': reserva.alumno.first_name,
            'surname': reserva.alumno.last_name,
        }

    if not settings.DEBUG:
        datos['auto_return'] = 'approved'
        datos['notification_url'] = f'{base}{reverse("cursos:pago_webhook")}'

    respuesta = _sdk().preference().create(datos)
    preferencia = respuesta.get('response', {})

    # Siempre usar init_point (sandbox_init_point está deprecado por MP)
    punto_inicio = 'init_point'

    if respuesta.get('status') != 201 or punto_inicio not in preferencia:
        raise RuntimeError(f'Mercado Pago rechazó la preferencia: {respuesta}')

    return preferencia[punto_inicio]


def _solicitar_reembolso(payment_id):
    """Solicita un reintegro total usando una clave idempotente."""
    url = f'https://api.mercadopago.com/v1/payments/{payment_id}/refunds'
    clave = str(uuid.uuid5(uuid.NAMESPACE_URL, f'eureka-refund-{payment_id}'))

    solicitud = Request(
        url,
        data=b'',
        method='POST',
        headers={
            'Authorization': f'Bearer {settings.MP_ACCESS_TOKEN}',
            'Content-Type': 'application/json',
            'X-Idempotency-Key': clave,
        },
    )

    try:
        with urlopen(solicitud, timeout=20) as respuesta:
            return respuesta.status, respuesta.read().decode('utf-8')
    except HTTPError as error:
        return error.code, error.read().decode('utf-8')
    except URLError as error:
        raise RuntimeError(f'No se pudo solicitar el reintegro: {error}') from error


def _intentar_reembolso(pago):
    try:
        estado_http, detalle = _solicitar_reembolso(pago.referencia_mp)
    except Exception:
        logger.exception('No se pudo reintegrar el pago %s', pago.referencia_mp)
        return

    if estado_http in (200, 201):
        pago.estado = Pago.Estado.REEMBOLSADO
        pago.observaciones = (
            f'Pago fuera del plazo de reserva. '
            f'Reintegro automático solicitado para MP #{pago.referencia_mp}.'
        )[:250]
        pago.save(update_fields=['estado', 'observaciones'])
        return

    logger.error(
        'Mercado Pago rechazó el reintegro %s: HTTP %s - %s',
        pago.referencia_mp,
        estado_http,
        detalle,
    )


def confirmar_pago(payment_id):
    """
    Confirma solo una reserva vigente.
    Si llegó tarde o duplicado, registra el pago y pide reintegro automático.
    """
    respuesta = _sdk().payment().get(payment_id)
    pago_mp = respuesta.get('response', {})

    if pago_mp.get('status') != 'approved':
        return None

    token = pago_mp.get('external_reference', '')

    try:
        reserva = ReservaCupo.objects.select_related(
            'alumno',
            'comision__periodo',
            'comision__curso',
        ).get(token=token)
    except ReservaCupo.DoesNotExist:
        raise ValueError('Mercado Pago devolvió una reserva de cupo inválida.')

    debe_reintegrarse = False

    with transaction.atomic():
        pago = Pago.objects.filter(referencia_mp=str(payment_id)).first()

        if pago is None:
            pago = Pago.objects.create(
                alumno=reserva.alumno,
                reserva=reserva,
                concepto=Pago.Concepto.MATRICULA,
                estado=Pago.Estado.REEMBOLSO_PENDIENTE,
                anio=reserva.comision.periodo.inicio_cursada.year,
                monto=int(pago_mp.get('transaction_amount') or reserva.monto),
                medio=Pago.Medio.MERCADO_PAGO,
                fecha_pago=timezone.localdate(),
                referencia_mp=str(payment_id),
                observaciones=f'Pago aprobado por Mercado Pago #{payment_id}',
            )

            inscripcion = confirmar_reserva_pagada(reserva.pk, payment_id)

            if inscripcion:
                pago.inscripcion = inscripcion
                pago.estado = Pago.Estado.APLICADO
                pago.save(update_fields=['inscripcion', 'estado'])
            else:
                debe_reintegrarse = True

        elif pago.estado == Pago.Estado.REEMBOLSO_PENDIENTE:
            debe_reintegrarse = True

    if debe_reintegrarse:
        _intentar_reembolso(pago)
        pago.refresh_from_db()

    return pago