import json
import logging
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from django.shortcuts import get_object_or_404
import mercadopago
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .inscripcion import confirmar_reserva_pagada
from .models import Pago, ReservaCupo, Inscripcion, Tarifa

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

    if token.startswith('CUOTA:'):
        partes = token.split(':')
        if len(partes) != 5:
            raise ValueError('Referencia de cuota inválida en Mercado Pago.')
        _, ins_id, anio_str, mes_str, alumno_id = partes
        inscripcion = get_object_or_404(
            Inscripcion.objects.select_related('alumno', 'comision__curso'),
            pk=int(ins_id),
            alumno_id=int(alumno_id),
        )
        with transaction.atomic():
            pago_existente = Pago.objects.filter(
                referencia_mp=str(payment_id),
            ).first()
            if pago_existente:
                return pago_existente

            duplicado_mes = Pago.objects.filter(
                alumno=inscripcion.alumno,
                inscripcion=inscripcion,
                concepto=Pago.Concepto.MENSUALIDAD,
                anio=int(anio_str),
                mes=int(mes_str),
                estado=Pago.Estado.APLICADO,
            ).first()
            if duplicado_mes:
                return duplicado_mes

            pago = Pago.objects.create(
                alumno=inscripcion.alumno,
                inscripcion=inscripcion,
                concepto=Pago.Concepto.MENSUALIDAD,
                estado=Pago.Estado.APLICADO,
                anio=int(anio_str),
                mes=int(mes_str),
                monto=int(pago_mp.get('transaction_amount') or 0),
                medio=Pago.Medio.MERCADO_PAGO,
                fecha_pago=timezone.localdate(),
                referencia_mp=str(payment_id),
                observaciones=f'Cuota {int(mes_str):02d}/{int(anio_str)} aprobada en MP #{payment_id}',
            )
        return pago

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

def obtener_tarifa_cuota(curso, anio, dia):
    """Devuelve (tarifa, mensaje_error) según el día del mes."""
    if dia < 1 or dia > 20:
        return None, (
            'Después del día 20 la cuota debe regularizarse de forma presencial en administración.'
        )

    anio_objetivo = anio
    if not curso.tarifas.filter(anio=anio_objetivo, monto__isnull=False).exists():
        ultima_tarifa = curso.tarifas.filter(monto__isnull=False).order_by('-anio').first()
        if ultima_tarifa:
            anio_objetivo = ultima_tarifa.anio

    queryset = curso.tarifas.filter(
        anio=anio_objetivo,
        dia_desde__lte=dia,
        dia_hasta__gte=dia,
        monto__isnull=False,
    )
    if dia <= 15:
        tarifa = (
            queryset.filter(medio=Tarifa.Medio.TRANSFERENCIA).order_by('dia_desde').first()
            or queryset.filter(medio='').order_by('dia_desde').first()
        )
    else:
        tarifa = queryset.filter(medio='').order_by('dia_desde').first()

    if tarifa is None:
        return None, 'No hay una tarifa online configurada para el día de hoy en este curso.'
    return tarifa, None


def crear_preferencia_cuota(alumno, inscripcion, anio, mes, monto):
    """Crea un checkout de Mercado Pago para pagar la cuota mensual de una inscripción."""
    base = settings.SITE_URL.rstrip('/')
    retorno = f'{base}{reverse("cursos:pago_retorno")}'
    datos = {
        'items': [{
            'title': f'Cuota {mes:02d}/{anio} · {inscripcion.comision.curso.nombre}',
            'quantity': 1,
            'unit_price': float(monto),
            'currency_id': 'ARS',
        }],
        'external_reference': f'CUOTA:{inscripcion.pk}:{anio}:{mes}:{alumno.pk}',
        'back_urls': {
            'success': retorno,
            'pending': retorno,
            'failure': retorno,
        },
    }
    if getattr(settings, 'MP_EMAIL_PRUEBA', ''):
        datos['payer'] = {'email': settings.MP_EMAIL_PRUEBA}
    elif not settings.DEBUG:
        datos['payer'] = {
            'email': alumno.email,
            'name': alumno.first_name,
            'surname': alumno.last_name,
        }
    if not settings.DEBUG:
        datos['auto_return'] = 'approved'
        datos['notification_url'] = f'{base}{reverse("cursos:pago_webhook")}'

    respuesta = _sdk().preference().create(datos)
    preferencia = respuesta.get('response', {})
    if respuesta.get('status') != 201 or 'init_point' not in preferencia:
        raise RuntimeError(f'Mercado Pago rechazó la preferencia de cuota: {respuesta}')
    return preferencia['init_point']