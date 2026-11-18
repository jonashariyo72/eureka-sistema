from datetime import timedelta
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import Usuario
from accounts.permisos import solo_admin
from cursos.asistencia import png_qr, url_asistencia
from cursos.models import Asistencia, Comision, Curso, Inscripcion, Pago, SesionClase, Tarifa

from .forms import SesionForm


@solo_admin
def inicio(request):
    hoy = timezone.localdate()
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    fin_semana = inicio_semana + timedelta(days=6)

    alumnos_activos = (
        Usuario.objects
        .filter(
            rol=Usuario.Rol.ALUMNO,
            inscripciones__estado=Inscripcion.Estado.CONFIRMADA,
        )
        .distinct()
        .count()
    )

    clases_hoy = (
        SesionClase.objects
        .filter(fecha=hoy)
        .select_related('comision__curso', 'comision__periodo')
        .order_by('hora_inicio')
    )

    clases_semana = (
        SesionClase.objects
        .filter(fecha__range=(inicio_semana, fin_semana))
        .select_related('comision__curso', 'comision__periodo')
        .order_by('fecha', 'hora_inicio')
    )

    return render(request, 'panel/inicio.html', {
        'hoy': hoy,
        'alumnos_activos': alumnos_activos,
        'clases_hoy': clases_hoy,
        'clases_semana': clases_semana,
    })


# En alumnos_cursos(request), agregá soporte para inscribir manualmente o dar de baja:
@solo_admin
def alumnos_cursos(request):
    hoy = timezone.localdate()

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'inscribir':
            alumno = get_object_or_404(Usuario, pk=request.POST.get('alumno_id'))
            comision = get_object_or_404(Comision, pk=request.POST.get('comision_id'))
            forzada = request.POST.get('forzada') == 'on'

            inscripcion, creada = Inscripcion.objects.get_or_create(
                alumno=alumno,
                comision=comision,
                defaults={
                    'estado': Inscripcion.Estado.CONFIRMADA,
                    'origen': Inscripcion.Origen.ADMIN,
                    'forzada': forzada,
                    'notas': request.POST.get('notas', '').strip(),
                },
            )
            if not creada:
                inscripcion.estado = Inscripcion.Estado.CONFIRMADA
                inscripcion.origen = Inscripcion.Origen.ADMIN
                inscripcion.forzada = forzada
                inscripcion.save()
            messages.success(request, f'{alumno.get_full_name() or alumno.email} fue inscripto en {comision.curso.nombre}.')
            return redirect('panel:alumnos_cursos')

        elif accion == 'baja':
            inscripcion = get_object_or_404(Inscripcion, pk=request.POST.get('inscripcion_id'))
            inscripcion.estado = Inscripcion.Estado.CANCELADA
            inscripcion.save(update_fields=['estado'])
            messages.info(request, f'Se dio de baja a {inscripcion.alumno.get_full_name() or inscripcion.alumno.email}.')
            return redirect('panel:alumnos_cursos')

    curso_id = request.GET.get('curso')
    cursos = Curso.objects.filter(activo=True).order_by('nombre')
    alumnos = Usuario.objects.filter(rol=Usuario.Rol.ALUMNO).order_by('last_name', 'first_name', 'email')
    todas_comisiones = Comision.objects.filter(periodo__fin_cursada__gte=hoy).select_related('curso', 'periodo').order_by('curso__nombre')

    comisiones = todas_comisiones.prefetch_related('inscripciones__alumno')
    if curso_id and curso_id.isdigit():
        comisiones = comisiones.filter(curso_id=int(curso_id))

    datos_comisiones = []
    for c in comisiones:
        confirmadas = [i for i in c.inscripciones.all() if i.estado == Inscripcion.Estado.CONFIRMADA]
        datos_comisiones.append({
            'comision': c,
            'inscriptos': confirmadas,
            'ocupados': len(confirmadas),
            'libres': max(c.cupo - len(confirmadas), 0),
        })

    return render(request, 'panel/alumnos_cursos.html', {
        'cursos': cursos,
        'alumnos': alumnos,
        'todas_comisiones': todas_comisiones,
        'curso_seleccionado': int(curso_id) if curso_id and curso_id.isdigit() else None,
        'datos_comisiones': datos_comisiones,
    })

@solo_admin
def pagos_gestion(request):
    hoy = timezone.localdate()

    # Registro manual de cuota desde el panel
    if request.method == 'POST':
        inscripcion_id = request.POST.get('inscripcion_id')
        mes = int(request.POST.get('mes', hoy.month))
        anio = int(request.POST.get('anio', hoy.year))
        monto = int(request.POST.get('monto', 0))
        medio = request.POST.get('medio')
        observaciones = request.POST.get('observaciones', '').strip()

        inscripcion = get_object_or_404(Inscripcion, pk=inscripcion_id)

        if Pago.objects.filter(inscripcion=inscripcion, concepto=Pago.Concepto.MENSUALIDAD, anio=anio, mes=mes).exists():
            messages.warning(request, f'{inscripcion.alumno.get_full_name() or inscripcion.alumno.email} ya tiene registrada la cuota de {mes}/{anio}.')
        elif monto > 0 and medio in (Pago.Medio.EFECTIVO, Pago.Medio.TRANSFERENCIA):
            Pago.objects.create(
                alumno=inscripcion.alumno,
                inscripcion=inscripcion,
                concepto=Pago.Concepto.MENSUALIDAD,
                estado=Pago.Estado.APLICADO,
                anio=anio,
                mes=mes,
                monto=monto,
                medio=medio,
                fecha_pago=hoy,
                registrado_por=request.user,
                observaciones=observaciones,
            )
            messages.success(request, f'Cuota de {inscripcion.alumno.get_full_name() or inscripcion.alumno.email} registrada por ${monto:,}.'.replace(',', '.'))
        else:
            messages.error(request, 'Completá un monto válido y seleccioná el medio de pago.')

        return redirect('panel:pagos_gestion')

    inscripciones_activas = (
        Inscripcion.objects
        .filter(estado=Inscripcion.Estado.CONFIRMADA)
        .select_related('alumno', 'comision__curso', 'comision__periodo')
        .order_by('alumno__last_name', 'alumno__first_name')
    )

    pagos_mes_ids = set(
        Pago.objects.filter(
            concepto=Pago.Concepto.MENSUALIDAD,
            anio=hoy.year,
            mes=hoy.month,
            estado=Pago.Estado.APLICADO,
        ).values_list('inscripcion_id', flat=True)
    )

    pendientes_mes = [i for i in inscripciones_activas if i.pk not in pagos_mes_ids]
    en_mora = hoy.day > 20

    ultimos_pagos = (
        Pago.objects
        .select_related('alumno', 'inscripcion__comision__curso')
        .order_by('-fecha_pago', '-creado')[:30]
    )

    pagos_revision = Pago.objects.filter(estado=Pago.Estado.REVISION).select_related('alumno', 'inscripcion__comision__curso')

    return render(request, 'panel/pagos_gestion.html', {
        'hoy': hoy,
        'inscripciones_activas': inscripciones_activas,
        'pendientes_mes': pendientes_mes,
        'en_mora': en_mora,
        'ultimos_pagos': ultimos_pagos,
        'pagos_revision': pagos_revision,
    })


@solo_admin
def estadisticas(request):
    hoy = timezone.localdate()

    alumnos_activos = Usuario.objects.filter(
        rol=Usuario.Rol.ALUMNO,
        inscripciones__estado=Inscripcion.Estado.CONFIRMADA,
    ).distinct().count()

    matriculas_cobradas = Pago.objects.filter(
        concepto=Pago.Concepto.MATRICULA,
        estado=Pago.Estado.APLICADO,
    ).count()

    recaudacion_matriculas = Pago.objects.filter(
        concepto=Pago.Concepto.MATRICULA,
        estado=Pago.Estado.APLICADO,
    ).aggregate(total=Sum('monto'))['total'] or 0

    mensualidades_mes = Pago.objects.filter(
        concepto=Pago.Concepto.MENSUALIDAD,
        anio=hoy.year,
        mes=hoy.month,
        estado=Pago.Estado.APLICADO,
    ).count()

    recaudacion_mes = Pago.objects.filter(
        concepto=Pago.Concepto.MENSUALIDAD,
        anio=hoy.year,
        mes=hoy.month,
        estado=Pago.Estado.APLICADO,
    ).aggregate(total=Sum('monto'))['total'] or 0

    comisiones_ocupacion = (
        Comision.objects
        .filter(periodo__fin_cursada__gte=hoy)
        .select_related('curso', 'periodo')
        .annotate(
            ocupados=Count('inscripciones', filter=Q(inscripciones__estado=Inscripcion.Estado.CONFIRMADA))
        )
        .order_by('-ocupados', 'curso__nombre')
    )

    return render(request, 'panel/estadisticas.html', {
        'hoy': hoy,
        'alumnos_activos': alumnos_activos,
        'matriculas_cobradas': matriculas_cobradas,
        'recaudacion_matriculas': recaudacion_matriculas,
        'mensualidades_mes': mensualidades_mes,
        'recaudacion_mes': recaudacion_mes,
        'comisiones_ocupacion': comisiones_ocupacion,
    })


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
                .order_by('-fecha', '-hora_inicio')[:15])
    return render(request, 'panel/asistencia_nueva.html', {'form': form, 'sesiones': sesiones})


@solo_admin
def asistencia_sesion(request, sesion_id):
    sesion = get_object_or_404(
        SesionClase.objects.select_related('comision__curso', 'comision__periodo'),
        pk=sesion_id,
    )
    inscriptos = (
        Inscripcion.objects
        .filter(comision=sesion.comision, estado=Inscripcion.Estado.CONFIRMADA)
        .select_related('alumno')
        .order_by('alumno__last_name', 'alumno__first_name')
    )
    presentes_ids = set(sesion.asistencias.values_list('alumno_id', flat=True))

    return render(request, 'panel/asistencia_sesion.html', {
        'sesion': sesion,
        'inscriptos': inscriptos,
        'presentes_ids': presentes_ids,
    })


@solo_admin
@require_POST
def asistencia_manual(request, sesion_id, alumno_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id)
    alumno = get_object_or_404(Usuario, pk=alumno_id)

    asistencia, creada = Asistencia.objects.get_or_create(
        sesion=sesion,
        alumno=alumno,
        defaults={'metodo': Asistencia.Metodo.MANUAL},
    )
    if not creada:
        asistencia.delete()
        messages.info(request, f'Se quitó el presente de {alumno.get_full_name()}.')
    else:
        messages.success(request, f'Presente manual registrado para {alumno.get_full_name()}.')

    return redirect('panel:asistencia_sesion', sesion_id=sesion.pk)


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