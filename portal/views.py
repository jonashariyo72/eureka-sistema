from django.contrib.auth.decorators import login_required
from django.shortcuts import render

# Datos de ejemplo: se reemplazan por modelos cuando tengamos las reglas
CURSOS_EJEMPLO = [
    {'nombre': 'Ejemplo: Producción musical', 'lugares': 9},
    {'nombre': 'Ejemplo: DJ inicial', 'lugares': 0},
    {'nombre': 'Ejemplo: Canto', 'lugares': 4},
]

def home(request):
    return render(request, 'portal/home.html')

def cursos(request):
    return render(request, 'portal/cursos.html', {'cursos': CURSOS_EJEMPLO})

def turnos(request):
    return render(request, 'portal/turnos.html')

@login_required
def mi_cuenta(request):
    return render(request, 'portal/mi_cuenta.html')