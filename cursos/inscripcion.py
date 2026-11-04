from datetime import timedelta
from .models import Comision, Inscripcion, Matricula
from django.db import transaction
from django.utils import timezone

from .models import Inscripcion

HORAS_RESERVA = 48


class YaInscripto(Exception):
    pass


def lugares_ocupados(comision):
    """Cuenta los lugares que no están libres: reservas, confirmadas y ocupadas por cupo."""
    return comision.inscripciones.filter(
        estado__in=[Inscripcion.Estado.RESERVADA, Inscripcion.Estado.CONFIRMADA],
    ).count()


def hay_cupo(comision):
    return lugares_ocupados(comision) < comision.cupo


@transaction.atomic
def inscribir(alumno, comision, origen=Inscripcion.Origen.WEB, forzar=False, notas=''):
    """
    Reserva un lugar en la comisión.
    - Si hay cupo: queda RESERVADA por 48 horas hasta que pague.
    - Si no hay cupo: queda en LISTA DE ESPERA.
    - Si forzar=True (solo administración): se reserva aunque no haya cupo, marcada como forzada.
    """
    # Bloquea la comisión para que dos inscripciones simultáneas no ocupen el último lugar
    comision = type(comision).objects.select_for_update().get(pk=comision.pk)

    existente = Inscripcion.objects.filter(
        alumno=alumno, comision=comision,
        estado__in=[Inscripcion.Estado.RESERVADA, Inscripcion.Estado.CONFIRMADA, Inscripcion.Estado.ESPERA],
    ).first()
    if existente:
        raise YaInscripto(f'{alumno} ya está anotado en {comision}.')

    if hay_cupo(comision) or forzar:
        return Inscripcion.objects.create(
            alumno=alumno,
            comision=comision,
            estado=Inscripcion.Estado.RESERVADA,
            origen=origen,
            vence_en=timezone.now() + timedelta(hours=HORAS_RESERVA),
            forzada=forzar and not hay_cupo(comision),
            notas=notas,
        )

    return Inscripcion.objects.create(
        alumno=alumno,
        comision=comision,
        estado=Inscripcion.Estado.ESPERA,
        origen=origen,
        notas=notas,
    )


@transaction.atomic
def liberar_vencidas():
    """
    Pasa a VENCIDA las reservas sin pagar después de 48 horas
    y promueve al primero de la lista de espera de cada comisión.
    """
    ahora = timezone.now()
    vencidas = list(
        Inscripcion.objects.select_for_update().filter(
            estado=Inscripcion.Estado.RESERVADA, vence_en__lt=ahora,
        )
    )

    comisiones_afectadas = set()
    for inscripcion in vencidas:
        inscripcion.estado = Inscripcion.Estado.VENCIDA
        inscripcion.save(update_fields=['estado'])
        comisiones_afectadas.add(inscripcion.comision_id)

    promovidas = 0
    for comision_id in comisiones_afectadas:
        promovidas += _promover_espera(comision_id)

    return len(vencidas), promovidas


def _promover_espera(comision_id):
    from .models import Comision
    comision = Comision.objects.select_for_update().get(pk=comision_id)
    promovidas = 0
    while hay_cupo(comision):
        siguiente = (Inscripcion.objects
                     .filter(comision=comision, estado=Inscripcion.Estado.ESPERA)
                     .order_by('creada').first())
        if not siguiente:
            break
        siguiente.estado = Inscripcion.Estado.RESERVADA
        siguiente.vence_en = timezone.now() + timedelta(hours=HORAS_RESERVA)
        siguiente.save(update_fields=['estado', 'vence_en'])
        promovidas += 1
    return promovidas

def monto_matricula(alumno, periodo):
    """0 si el alumno viene de un periodo anterior confirmado; si no, la matrícula del año."""
    viene_de_periodo_anterior = Inscripcion.objects.filter(
        alumno=alumno,
        estado=Inscripcion.Estado.CONFIRMADA,
        comision__periodo__fin_cursada__lt=periodo.inicio_cursada,
    ).exists()
    if viene_de_periodo_anterior:
        return 0
    matricula = Matricula.objects.filter(anio=periodo.inicio_cursada.year).first()
    return matricula.monto if matricula else 22500