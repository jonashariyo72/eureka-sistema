import mercadopago
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from .inscripcion import CursoCompleto, confirmar_lugar
from .models import Comision, Inscripcion


def _sdk():
    return mercadopago.SDK(settings.MP_ACCESS_TOKEN)


def crear_preferencia(alumno, comision, monto):
    """Cobro de matrícula. El lugar no se reserva: se ocupa solo si el pago se aprueba."""
    base = settings.SITE_URL.rstrip('/')
    datos = {
        'items': [{
            'title': f'Matrícula · {comision.curso.nombre}',
            'quantity': 1,
            'unit_price': float(monto),
            'currency_id': 'ARS',
        }],
        'payer': {'email': alumno.email, 'name': alumno.first_name, 'surname': alumno.last_name},
        'external_reference': f'{alumno.pk}-{comision.pk}',
        'back_urls': {
            'success': f'{base}/curso/pago/retorno/',
            'pending': f'{base}/curso/pago/retorno/',
            'failure': f'{base}/curso/pago/retorno/',
        },
    }
    respuesta = _sdk().preference().create(datos)
    if respuesta.get('status') != 201 or 'init_point' not in respuesta.get('response', {}):
        raise RuntimeError(f'Mercado Pago rechazó la preferencia: {respuesta}')
    return respuesta['response']['init_point']


@transaction.atomic
def confirmar_pago(payment_id):
    """Si el pago está aprobado, confirma el lugar."""
    pago = _sdk().payment().get(payment_id)['response']
    if pago.get('status') != 'approved':
        return None

    alumno_id, comision_id = (int(valor) for valor in pago['external_reference'].split('-'))
    alumno = get_user_model().objects.get(pk=alumno_id)
    comision = Comision.objects.get(pk=comision_id)
    try:
        return confirmar_lugar(
            alumno,
            comision,
            origen=Inscripcion.Origen.WEB,
            notas=f'Pagado en MP {payment_id}',
        )
    except CursoCompleto:
        # Caso excepcional: dos pagos simultáneos por el último lugar. Se confirma igual, según lo acordado.
        return confirmar_lugar(
            alumno,
            comision,
            origen=Inscripcion.Origen.WEB,
            notas=f'Pagado en MP {payment_id} | cupo superado (simultáneo)',
            forzar=True,
        )