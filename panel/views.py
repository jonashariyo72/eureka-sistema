from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.permisos import solo_admin
from cursos.asistencia import png_qr, url_asistencia
from cursos.models import SesionClase

from .forms import SesionForm


@solo_admin
def asistencia_nueva(request):
    if request.method == 'POST':
        form = SesionForm(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            sesion, _ = SesionClase.objects.update_or_create(
                comision=datos['comision'],
                fecha=datos['fecha'],
                hora_inicio=datos['hora_inicio'],
                defaults={'hora_fin': datos['hora_fin'], 'activa': True},
            )
            messages.success(request, 'Clase creada. Mostrá el QR a los alumnos.')
            return redirect('panel:asistencia_sesion', sesion_id=sesion.pk)
    else:
        form = SesionForm(initial={'fecha': timezone.localdate()})

    sesiones = (SesionClase.objects
                .select_related('comision__curso', 'comision__periodo')
                .order_by('-fecha', '-hora_inicio')[:10])
    return render(request, 'panel/asistencia_nueva.html', {'form': form, 'sesiones': sesiones})


@solo_admin
def asistencia_sesion(request, sesion_id):
    sesion = get_object_or_404(
        SesionClase.objects.select_related('comision__curso', 'comision__periodo'),
        pk=sesion_id,
    )
    return render(request, 'panel/asistencia_sesion.html', {'sesion': sesion})


@solo_admin
def qr_png(request, sesion_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id, activa=True)
    respuesta = HttpResponse(png_qr(url_asistencia(sesion)), content_type='image/png')
    respuesta['Cache-Control'] = 'no-store'
    return respuesta


@solo_admin
@require_GET
def asistentes_json(request, sesion_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id)
    asistencias = sesion.asistencias.select_related('alumno').order_by('registrada')
    return JsonResponse({
        'url': url_asistencia(sesion),
        'asistentes': [{
            'nombre': a.alumno.get_full_name() or a.alumno.email,
            'hora': timezone.localtime(a.registrada).strftime('%H:%M'),
            'metodo': a.get_metodo_display(),
        } for a in asistencias],
    })