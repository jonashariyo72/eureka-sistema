from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from cursos.models import Curso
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
            # Se muestra la ventana que cierra primero
            periodo = min((c.periodo for c in vigentes), key=lambda p: p.inscripcion_hasta)
            lugares = sum(c.cupo for c in vigentes if c.periodo_id == periodo.id)
            estado = 'proximamente' if periodo.inscripcion_desde > hoy else estado_cupos(lugares)
        else:
            lugares = 0
            estado = 'proximamente'

        lista.append({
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


@login_required
def mi_cuenta(request):
    return render(request, 'portal/mi_cuenta.html')