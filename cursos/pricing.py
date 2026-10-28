# cursos/pricing.py
from .models import Tarifa


class DeudaVencida(Exception):
    """Pasó el día 20: hay que regularizar antes de seguir cursando."""


class TarifaNoDefinida(Exception):
    """No hay tarifa cargada para ese día y medio de pago."""


def monto_cuota(curso, fecha_pago, medio, anio=None):
    """Devuelve el monto a pagar, o None si está a confirmar."""
    anio = anio or fecha_pago.year
    dia = fecha_pago.day

    if dia > 20:
        raise DeudaVencida(f'El día {dia} ya pasó del 20: hay que regularizar la deuda.')

    candidatas = Tarifa.objects.filter(
        curso=curso, anio=anio, dia_desde__lte=dia, dia_hasta__gte=dia,
    )
    # Primero la tarifa del medio de pago elegido; si no hay, la general
    tarifa = candidatas.filter(medio=medio).first() or candidatas.filter(medio='').first()

    if tarifa is None:
        raise TarifaNoDefinida(f'{curso} · día {dia} · {medio}: falta cargar la tarifa.')

    return tarifa.monto  # None = a confirmar