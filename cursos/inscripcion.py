from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import ClaveMatricula, CanjeClaveMatricula
from .models import Comision, Inscripcion, Matricula, ReservaCupo


MATRICULA_POR_DEFECTO = 22500
DIAS_SIN_CURSAR = 92


class YaInscripto(Exception):
    pass


class CursoCompleto(Exception):
    pass


def liberar_reservas_vencidas(comision, ahora=None):
    ahora = ahora or timezone.now()
    return ReservaCupo.objects.filter(
        comision=comision,
        estado=ReservaCupo.Estado.ACTIVA,
        vence_en__lte=ahora,
    ).update(estado=ReservaCupo.Estado.VENCIDA)


def lugares_ocupados(comision, ahora=None):
    """Cupos confirmados más reservas activas que todavía no vencieron."""
    ahora = ahora or timezone.now()

    confirmados = comision.inscripciones.filter(
        estado=Inscripcion.Estado.CONFIRMADA,
    ).count()

    reservados = comision.reservas_cupo.filter(
        estado=ReservaCupo.Estado.ACTIVA,
        vence_en__gt=ahora,
    ).count()

    return confirmados + reservados


def hay_cupo(comision):
    return lugares_ocupados(comision) < comision.cupo


def inscripcion_activa(alumno, comision):
    return Inscripcion.objects.filter(
        alumno=alumno,
        comision=comision,
        estado=Inscripcion.Estado.CONFIRMADA,
    ).first()


def inscripcion_activa_en_curso_periodo(alumno, comision):
    return Inscripcion.objects.filter(
        alumno=alumno,
        comision__curso=comision.curso,
        comision__periodo=comision.periodo,
        estado=Inscripcion.Estado.CONFIRMADA,
    ).select_related('comision').first()


@transaction.atomic
def reservar_cupo_para_pago(alumno, comision, monto):
    """
    Reserva internamente un lugar durante el checkout.
    No crea una inscripción visible para el alumno.
    """
    comision = Comision.objects.select_related('curso', 'periodo').select_for_update().get(pk=comision.pk)
    ahora = timezone.now()

    liberar_reservas_vencidas(comision, ahora)

    existente = inscripcion_activa(alumno, comision)
    if existente:
        raise YaInscripto(f'{alumno} ya tiene un lugar confirmado en esta comisión.')

    existente_curso = inscripcion_activa_en_curso_periodo(alumno, comision)
    if existente_curso:
        raise YaInscripto(
            f'{alumno} ya tiene un lugar confirmado en {comision.curso} para {comision.periodo}.'
        )

    reserva_existente = ReservaCupo.objects.filter(
        alumno=alumno,
        comision=comision,
        estado=ReservaCupo.Estado.ACTIVA,
        vence_en__gt=ahora,
    ).first()

    if reserva_existente:
        return reserva_existente

    if not hay_cupo(comision):
        raise CursoCompleto(f'La comisión {comision} no tiene lugares disponibles.')

    return ReservaCupo.objects.create(
        alumno=alumno,
        comision=comision,
        monto=monto,
        vence_en=ahora + timedelta(minutes=settings.RESERVA_CUPO_MINUTOS),
    )


@transaction.atomic
def cancelar_reserva(reserva):
    ReservaCupo.objects.filter(
        pk=reserva.pk,
        estado=ReservaCupo.Estado.ACTIVA,
    ).update(estado=ReservaCupo.Estado.CANCELADA)


@transaction.atomic
def confirmar_reserva_pagada(reserva_id, payment_id):
    """
    Convierte una reserva vigente en inscripción confirmada.
    Devuelve la inscripción o None si ya venció/no puede utilizarse.
    """
    reserva = (
        ReservaCupo.objects
        .select_for_update()
        .select_related('alumno', 'comision__curso', 'comision__periodo')
        .get(pk=reserva_id)
    )

    Comision.objects.select_for_update().get(pk=reserva.comision_id)
    ahora = timezone.now()

    if (
        reserva.estado != ReservaCupo.Estado.ACTIVA
        or reserva.vence_en <= ahora
    ):
        if reserva.estado == ReservaCupo.Estado.ACTIVA:
            reserva.estado = ReservaCupo.Estado.VENCIDA
            reserva.save(update_fields=['estado'])
        return None

    existente = inscripcion_activa(reserva.alumno, reserva.comision)
    if existente:
        reserva.estado = ReservaCupo.Estado.CONFIRMADA
        reserva.save(update_fields=['estado'])
        return existente

    existente_curso = inscripcion_activa_en_curso_periodo(reserva.alumno, reserva.comision)
    if existente_curso:
        reserva.estado = ReservaCupo.Estado.CANCELADA
        reserva.save(update_fields=['estado'])
        return existente_curso

    inscripcion = Inscripcion.objects.create(
        alumno=reserva.alumno,
        comision=reserva.comision,
        estado=Inscripcion.Estado.CONFIRMADA,
        origen=Inscripcion.Origen.WEB,
        notas=f'Matrícula pagada en Mercado Pago #{payment_id}',
    )

    reserva.estado = ReservaCupo.Estado.CONFIRMADA
    reserva.save(update_fields=['estado'])

    return inscripcion


@transaction.atomic
def confirmar_lugar(alumno, comision, origen=Inscripcion.Origen.WEB, notas='', forzar=False):
    comision = Comision.objects.select_related('curso', 'periodo').select_for_update().get(pk=comision.pk)

    existente = inscripcion_activa(alumno, comision)
    if existente:
        return existente

    sin_cupo = not hay_cupo(comision)
    if sin_cupo and not forzar:
        raise CursoCompleto(f'La comisión {comision} no tiene lugares disponibles.')

    return Inscripcion.objects.create(
        alumno=alumno,
        comision=comision,
        estado=Inscripcion.Estado.CONFIRMADA,
        origen=origen,
        forzada=forzar and sin_cupo,
        notas=notas[:200],
    )


def cargar_inscripcion_admin(alumno, comision, forzar=False, notas=''):
    if inscripcion_activa(alumno, comision):
        raise YaInscripto(f'{alumno} ya está anotado en {comision}.')

    existente_curso = inscripcion_activa_en_curso_periodo(alumno, comision)
    if existente_curso:
        raise YaInscripto(
            f'{alumno} ya tiene una inscripción activa en {comision.curso} ({existente_curso.comision.dia_hora}). Usá cambiar de comisión.'
        )

    return confirmar_lugar(
        alumno,
        comision,
        origen=Inscripcion.Origen.ADMIN,
        notas=notas or 'Cargada por administración',
        forzar=forzar,
    )


def tiene_matricula_exenta(alumno):
    return CanjeClaveMatricula.objects.filter(alumno=alumno).exists()


def monto_matricula(alumno, periodo):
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