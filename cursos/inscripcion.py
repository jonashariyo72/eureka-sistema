from datetime import timedelta

from django.db import transaction

from accounts.models import ClaveMatricula
from .models import Comision, Inscripcion, Matricula

MATRICULA_POR_DEFECTO = 22500
DIAS_SIN_CURSAR = 92


class YaInscripto(Exception):
    pass


class CursoCompleto(Exception):
    pass


def lugares_ocupados(comision):
    """Ocupa lugar quien tiene la inscripción confirmada (pago aprobado o carga de administración)."""
    return comision.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()


def hay_cupo(comision):
    return lugares_ocupados(comision) < comision.cupo


def inscripcion_activa(alumno, comision):
    return Inscripcion.objects.filter(
        alumno=alumno,
        comision=comision,
        estado=Inscripcion.Estado.CONFIRMADA,
    ).first()


@transaction.atomic
def confirmar_lugar(alumno, comision, origen=Inscripcion.Origen.WEB, notas='', forzar=False):
    """
    Única función que ocupa un lugar. Si el cupo está completo y no se fuerza desde administración,
    levanta CursoCompleto. Si el alumno ya estaba confirmado, devuelve la misma inscripción.
    """
    comision = Comision.objects.select_for_update().get(pk=comision.pk)

    existente = inscripcion_activa(alumno, comision)
    if existente:
        return existente

    if not hay_cupo(comision) and not forzar:
        raise CursoCompleto(f'La comisión {comision} no tiene lugares disponibles.')

    return Inscripcion.objects.create(
        alumno=alumno,
        comision=comision,
        estado=Inscripcion.Estado.CONFIRMADA,
        origen=origen,
        forzada=forzar and not hay_cupo(comision),
        notas=notas[:200],
    )


def cargar_inscripcion_admin(alumno, comision, forzar=False, notas=''):
    if inscripcion_activa(alumno, comision):
        raise YaInscripto(f'{alumno} ya está anotado en {comision}.')
    return confirmar_lugar(
        alumno,
        comision,
        origen=Inscripcion.Origen.ADMIN,
        notas=notas or 'Cargada por administración',
        forzar=forzar,
    )


def tiene_matricula_exenta(alumno):
    return ClaveMatricula.objects.filter(usada_por=alumno).exists()


def monto_matricula(alumno, periodo):
    """0 si tiene clave de alumno existente o si continúa de un periodo anterior. Si no, la matrícula."""
    if tiene_matricula_exenta(alumno):
        return 0

    desde = periodo.inicio_cursada - timedelta(days=DIAS_SIN_CURSAR)
    continua = Inscripcion.objects.filter(
        alumno=alumno,
        estado=Inscripcion.Estado.CONFIRMADA,
        comision__periodo__inicio_cursada__lt=periodo.inicio_cursada,
        comision__periodo__fin_cursada__gte=desde,
    ).exists()
    if continua:
        return 0

    matricula = Matricula.objects.filter(anio=periodo.inicio_cursada.year).first()
    return matricula.monto if matricula else MATRICULA_POR_DEFECTO