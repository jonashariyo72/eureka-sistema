from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .utils import estado_cupos

# Datos de ejemplo. El precio queda "A confirmar" hasta tener la grilla real.
CURSOS_EJEMPLO = [
    {'nombre': 'Producción musical', 'nivel': 'Inicial', 'duracion': '8 semanas',
     'precio': 'A confirmar', 'lugares': 9, 'categoria': 'Producción',
     'imagen': 'img/fotos/eureka-equipo.jpg'},
    {'nombre': 'DJ inicial', 'nivel': 'Inicial', 'duracion': '6 semanas',
     'precio': 'A confirmar', 'lugares': 2, 'categoria': 'DJ',
     'imagen': 'img/fotos/eureka-dj-mezcla.jpg'},
    {'nombre': 'Canto', 'nivel': 'Todos los niveles', 'duracion': '8 semanas',
     'precio': 'A confirmar', 'lugares': 0, 'categoria': 'Canto',
     'imagen': 'img/fotos/eureka-dj-mujer.jpg'},
]


def home(request):
    return render(request, 'portal/home.html')


def cursos(request):
    lista = [{**curso, 'estado': estado_cupos(curso['lugares'])} for curso in CURSOS_EJEMPLO]
    return render(request, 'portal/cursos.html', {'cursos': lista})


def turnos(request):
    return render(request, 'portal/turnos.html')


@login_required
def mi_cuenta(request):
    return render(request, 'portal/mi_cuenta.html')