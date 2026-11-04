import mercadopago
from django.conf import settings
from django.db import transaction

from .models import Inscripcion


def _sdk():
    return mercadopago.SDK(settings.MP_ACCESS_TOKEN)


def crear_preferencia(inscripcion, monto):
    """Crea el cobro en Mercado Pago y devuelve la URL donde paga el alumno."""
    base = settings.SITE_URL.rstrip('/')
    alumno = inscripcion.alumno
    datos = {
        'items': [{
            'title': f'Matrícula · {inscripcion.comision.curso.nombre}',
            'quantity': 1,
            'unit_price': float(monto),
            'currency_id': 'ARS',
        }],
        'payer': {'email': alumno.email, 'name': alumno.first_name, 'surname': alumno.last_name},
        'external_reference': str(inscripcion.pk),
        'back_urls': {
            'success': f'{base}/cursos/pago/retorno/',
            'pending': f'{base}/cursos/pago/retorno/',
            'failure': f'{base}/cursos/pago/retorno/',
        },
    }
    respuesta = _sdk().preference().create(datos)
    if respuesta.get('status') != 201 or 'init_point' not in respuesta.get('response', {}):
        raise RuntimeError(f'Mercado Pago rechazó la preferencia: {respuesta}')
    return respuesta['response']['init_point']


@transaction.atomic
def confirmar_pago(payment_id):
    """Consulta el pago en Mercado Pago y, si está aprobado, confirma la inscripción."""
    pago = _sdk().payment().get(payment_id)['response']
    if pago.get('status') != 'approved':
        return None

    inscripcion = Inscripcion.objects.select_for_update().get(pk=int(pago['external_reference']))

    if inscripcion.estado == Inscripcion.Estado.CONFIRMADA:
        return inscripcion

    if inscripcion.estado != Inscripcion.Estado.RESERVADA:
        inscripcion.notas = f'REVISAR: pago fuera de término MP {payment_id}'[:200]
        inscripcion.save(update_fields=['notas'])
        return inscripcion

    inscripcion.estado = Inscripcion.Estado.CONFIRMADA
    inscripcion.vence_en = None
    inscripcion.notas = f'Pagado en MP {payment_id}'[:200]
    inscripcion.save(update_fields=['estado', 'vence_en', 'notas'])
    return inscripcion