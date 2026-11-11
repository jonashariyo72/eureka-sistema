from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from cursos.inscripcion import lugares_ocupados, tiene_matricula_exenta
from cursos.models import Curso, Inscripcion, Matricula

from .utils import estado_cupos


def home(request):
    return render(request, 'portal/home.html')


def cursos(request):
    hoy = timezone.localdate()
    lista = []

    queryset = (Curso.objects.filter(activo=True)
                .select_related('disciplina')
                .prefetch_related('comisiones__periodo'))

    for curso in queryset:
        vigentes = [c for c in curso.comisiones.all() if c.periodo.inscripcion_hasta >= hoy]

        if vigentes:
            periodo = min((c.periodo for c in vigentes), key=lambda p: p.inscripcion_hasta)
            lugares = sum(
                max(c.cupo - lugares_ocupados(c), 0)
                for c in vigentes if c.periodo_id == periodo.id
            )
            if periodo.inscripcion_desde > hoy:
                estado = 'proximamente'
            elif lugares == 0:
                estado = 'completo'
            else:
                estado = estado_cupos(lugares)
        else:
            lugares = 0
            estado = 'proximamente'

        lista.append({
            'pk': curso.pk,
            'nombre': curso.nombre,
            'nivel': curso.nivel or curso.disciplina.nombre,
            'duracion': curso.duracion,
            'precio': curso.precio_desde(),
            'lugares': lugares,
            'categoria': curso.disciplina.nombre,
            'imagen': curso.imagen,
            'estado': estado,
        })

    return render(request, 'portal/cursos.html', {'cursos': lista})


def turnos(request):
    return render(request, 'portal/turnos.html')


ESTADOS_VISUALES = {
    Inscripcion.Estado.CONFIRMADA: ('Confirmada', 'exito'),
    Inscripcion.Estado.CANCELADA: ('Dada de baja', 'agotado'),
}


def _item_inscripcion(ins):
    etiqueta, tono = ESTADOS_VISUALES.get(ins.estado, ('', 'neutro'))
    if ins.estado == Inscripcion.Estado.CONFIRMADA:
        pago = 'Pagada con Mercado Pago' if 'Pagado en MP' in (ins.notas or '') else 'Confirmada por administración'
    else:
        pago = '—'
    return {'obj': ins, 'etiqueta': etiqueta, 'tono': tono, 'pago': pago}


@login_required
def mi_cuenta(request):
    inscripciones = (Inscripcion.objects
                     .filter(alumno=request.user)
                     .select_related('comision__curso__disciplina', 'comision__periodo')
                     .order_by('-creada'))
    items = [_item_inscripcion(i) for i in inscripciones]

    activas = [i for i in items if i['obj'].estado == Inscripcion.Estado.CONFIRMADA]
    historial = [i for i in items if i['obj'].estado == Inscripcion.Estado.CANCELADA]
    matricula = Matricula.objects.order_by('-anio').first()

    return render(request, 'portal/mi_cuenta.html', {
        'activas': activas,
        'historial': historial,
        'con_pagos': activas,
        'matricula': matricula.monto if matricula else 0,
        'es_alumno': bool(activas),
        'hay_actividad': bool(items),
        'es_exento': tiene_matricula_exenta(request.user),
    })