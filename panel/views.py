from datetime import timedelta
import io
from cursos.asistencia import png_qr, url_asistencia
import qrcode
from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Usuario, ClaveMatricula
from accounts.permisos import solo_admin
from cursos.models import (
    Asistencia,
    Comision,
    Curso,
    Disciplina,
    Inscripcion,
    Matricula,
    Pago,
    Periodo,
    ReservaCupo,
    SesionClase,
    Tarifa,
)
from cursos.inscripcion import inscripcion_activa_en_curso_periodo

from .cronograma_2027 import DIAS_SEMANA, construir_grillas_salas
from .forms import (
    ComisionForm,
    CursoForm,
    DisciplinaForm,
    MatriculaForm,
    PeriodoForm,
    SesionForm,
    TarifaForm,
)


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
        'dias_semana': DIAS_SEMANA,
        'salas_cronograma': construir_grillas_salas(),
    })


@solo_admin
def asistencia_nueva(request):
    if request.method == 'POST':
        form = SesionForm(request.POST)
        if form.is_valid():
            try:
                sesion = form.save()
                messages.success(request, 'Clase creada. Ya podés proyectar el QR.')
                return redirect('panel:asistencia_sesion', sesion_id=sesion.pk)
            except IntegrityError:
                messages.error(request, 'Ya existe una clase creada para esa comisión en ese mismo día y horario.')
    else:
        form = SesionForm(initial={'fecha': timezone.localdate()})

    sesiones = (
        SesionClase.objects
        .select_related('comision__curso', 'comision__periodo')
        .order_by('-fecha', '-hora_inicio')[:15]
    )
    return render(request, 'panel/asistencia_nueva.html', {
        'form': form,
        'sesiones': sesiones,
    })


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
    asistencias = {
        a.alumno_id: a
        for a in Asistencia.objects.filter(sesion=sesion).select_related('alumno')
    }
    lista_alumnos = [
        {
            'alumno': insc.alumno,
            'asistencia': asistencias.get(insc.alumno_id),
        }
        for insc in inscriptos
    ]
    return render(request, 'panel/asistencia_sesion.html', {
        'sesion': sesion,
        'lista_alumnos': lista_alumnos,
        'total_presentes': len(asistencias),
        'total_inscriptos': len(lista_alumnos),
    })


@solo_admin
def qr_png(request, sesion_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id)
    contenido = url_asistencia(sesion)
    return HttpResponse(png_qr(contenido), content_type='image/png')


@solo_admin
def asistentes_json(request, sesion_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id)
    asistencias = (
        Asistencia.objects
        .filter(sesion=sesion)
        .select_related('alumno')
        .order_by('registrada')
    )
    datos = [
        {
            'id': a.alumno_id,
            'nombre': a.alumno.get_full_name() or a.alumno.email,
            'metodo': a.get_metodo_display(),
            'hora': timezone.localtime(a.registrada).strftime('%H:%M'),
        }
        for a in asistencias
    ]
    return JsonResponse({
        'url': url_asistencia(sesion),
        'asistentes': datos,
        'total': len(datos),
    })


@solo_admin
@require_POST
def asistencia_manual(request, sesion_id, alumno_id):
    sesion = get_object_or_404(SesionClase, pk=sesion_id)
    alumno = get_object_or_404(Usuario, pk=alumno_id)
    existente = Asistencia.objects.filter(sesion=sesion, alumno=alumno).first()
    if existente:
        existente.delete()
        messages.info(request, f'Se quitó el presente de {alumno.get_full_name() or alumno.email}.')
    else:
        Asistencia.objects.create(
            sesion=sesion,
            alumno=alumno,
            metodo=Asistencia.Metodo.MANUAL,
        )
        messages.success(request, f'Presente registrado para {alumno.get_full_name() or alumno.email}.')
    return redirect('panel:asistencia_sesion', sesion_id=sesion.pk)



@solo_admin
def alumnos_cursos(request):
    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'inscribir':
            alumno = get_object_or_404(Usuario, pk=request.POST.get('alumno_id'))
            comision = get_object_or_404(
                Comision.objects.select_related('curso', 'periodo'),
                pk=request.POST.get('comision_id'),
            )
            forzada = bool(request.POST.get('forzada'))

            existente_curso = inscripcion_activa_en_curso_periodo(alumno, comision)
            if existente_curso:
                if existente_curso.comision_id == comision.pk:
                    messages.warning(request, 'El alumno ya tiene una inscripción activa en esa comisión.')
                else:
                    messages.warning(
                        request,
                        f'El alumno ya está inscripto en {comision.curso.nombre} ({existente_curso.comision.dia_hora}). Usá "Cambiar a..." para moverlo de horario.',
                    )
                return redirect('panel:alumnos_cursos')

            ocupados = comision.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()
            if ocupados >= comision.cupo and not forzada:
                messages.error(request, 'La comisión está llena. Marcá "Forzar si está llena" para inscribir igual.')
                return redirect('panel:alumnos_cursos')

            insc, creada = Inscripcion.objects.get_or_create(
                alumno=alumno,
                comision=comision,
                defaults={
                    'estado': Inscripcion.Estado.CONFIRMADA,
                    'origen': Inscripcion.Origen.ADMIN,
                    'forzada': forzada,
                },
            )
            if not creada:
                insc.estado = Inscripcion.Estado.CONFIRMADA
                insc.origen = Inscripcion.Origen.ADMIN
                insc.forzada = forzada
                insc.save(update_fields=['estado', 'origen', 'forzada'])
                messages.success(request, 'Inscripción reactivada correctamente.')
            else:
                messages.success(request, 'Alumno inscripto correctamente.')
            return redirect('panel:alumnos_cursos')

        elif accion == 'baja':
            insc = get_object_or_404(Inscripcion, pk=request.POST.get('inscripcion_id'))
            insc.estado = Inscripcion.Estado.CANCELADA
            insc.save(update_fields=['estado'])
            messages.success(request, 'Alumno dado de baja de la comisión.')
            return redirect('panel:alumnos_cursos')

        elif accion == 'cambiar_comision':
            insc = get_object_or_404(
                Inscripcion.objects.select_related('comision__curso', 'comision__periodo', 'alumno'),
                pk=request.POST.get('inscripcion_id'),
                estado=Inscripcion.Estado.CONFIRMADA,
            )
            nueva_com = get_object_or_404(
                Comision.objects.select_related('curso', 'periodo'),
                pk=request.POST.get('nueva_comision_id'),
            )
            forzada = bool(request.POST.get('forzada'))

            if nueva_com.pk == insc.comision_id:
                messages.info(request, 'El alumno ya está en esa comisión.')
                return redirect('panel:alumnos_cursos')

            if nueva_com.curso_id != insc.comision.curso_id or nueva_com.periodo_id != insc.comision.periodo_id:
                messages.error(request, 'Solo podés mover al alumno a otra comisión del mismo curso y período.')
                return redirect('panel:alumnos_cursos')

            ocupados = nueva_com.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()
            if ocupados >= nueva_com.cupo and not forzada:
                messages.error(request, 'La comisión destino está llena. Marcá "Forzar si está llena" para moverlo igual.')
                return redirect('panel:alumnos_cursos')

            insc.comision = nueva_com
            insc.forzada = insc.forzada or forzada
            insc.save(update_fields=['comision', 'forzada'])
            messages.success(
                request,
                f'{insc.alumno.get_full_name() or insc.alumno.email} pasó a {nueva_com.dia_hora} ({nueva_com.periodo.nombre}).',
            )
            return redirect('panel:alumnos_cursos')

        elif accion == 'generar_clave':
            comision = get_object_or_404(
                Comision.objects.select_related('curso', 'periodo'),
                pk=request.POST.get('comision_id'),
            )
            forzada = bool(request.POST.get('forzada'))
            ocupados = comision.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()
            claves_pendientes = ClaveMatricula.objects.filter(
                comision=comision, activa=True, usada_por__isnull=True
            ).count()

            if (ocupados + claves_pendientes) >= comision.cupo and not forzada:
                messages.error(
                    request,
                    f'No quedan lugares libres en {comision.curso.nombre} ({comision.dia_hora}) — {ocupados} inscriptos y {claves_pendientes} claves pendientes. Marcá "Forzar si está llena" para generar una clave excepcional.',
                )
                return redirect('panel:alumnos_cursos')

            clave = ClaveMatricula.objects.create(
                curso=comision.curso,
                comision=comision,
                forzada=forzada,
                creada_por=request.user,
            )
            request.session['ultima_clave_generada_id'] = clave.pk
            messages.success(
                request,
                f'Clave única generada: {clave.codigo} para {comision.curso.nombre} · {comision.periodo.nombre} ({comision.dia_hora}).',
            )
            return redirect('panel:alumnos_cursos')

        elif accion == 'anular_clave':
            clave = get_object_or_404(ClaveMatricula, pk=request.POST.get('clave_id'), usada_por__isnull=True)
            clave.delete()
            messages.success(request, 'Clave pendiente eliminada.')
            return redirect('panel:alumnos_cursos')

    curso_param = request.GET.get('curso')
    curso_seleccionado = int(curso_param) if curso_param and curso_param.isdigit() else None

    comisiones_qs = (
        Comision.objects
        .select_related('curso', 'periodo')
        .order_by('curso__nombre', 'periodo__inicio_cursada')
    )
    if curso_seleccionado:
        comisiones_qs = comisiones_qs.filter(curso_id=curso_seleccionado)

    comisiones_hermanas_por_clave = {}
    for c in Comision.objects.select_related('periodo'):
        comisiones_hermanas_por_clave.setdefault((c.curso_id, c.periodo_id), []).append(c)

    datos_comisiones = []
    for com in comisiones_qs:
        inscriptos = list(
            com.inscripciones
            .filter(estado=Inscripcion.Estado.CONFIRMADA)
            .select_related('alumno')
            .order_by('alumno__last_name', 'alumno__first_name')
        )
        otras_comisiones = [
            c for c in comisiones_hermanas_por_clave.get((com.curso_id, com.periodo_id), [])
            if c.pk != com.pk
        ]
        datos_comisiones.append({
            'comision': com,
            'inscriptos': inscriptos,
            'ocupados': len(inscriptos),
            'otras_comisiones': otras_comisiones,
        })

    return render(request, 'panel/alumnos_cursos.html', {
        'alumnos': Usuario.objects.filter(rol=Usuario.Rol.ALUMNO).order_by('last_name', 'first_name', 'email'),
        'cursos': Curso.objects.filter(activo=True).order_by('nombre'),
        'todas_comisiones': Comision.objects.select_related('curso', 'periodo').order_by('curso__nombre'),
        'curso_seleccionado': curso_seleccionado,
        'datos_comisiones': datos_comisiones,
        'clave_recien_generada': (
         ClaveMatricula.objects.filter(pk=request.session.pop('ultima_clave_generada_id', None))
         .select_related('comision__curso', 'comision__periodo')
         .first()
     ),
    })


@solo_admin
def pagos_gestion(request):
    hoy = timezone.localdate()

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'registrar_pago':
            try:
                alumno = get_object_or_404(Usuario, pk=request.POST.get('alumno_id'))
                concepto = request.POST.get('concepto')
                medio = request.POST.get('medio')
                anio = int(request.POST.get('anio', hoy.year))
                monto = int(request.POST.get('monto'))
                mes_raw = request.POST.get('mes')
                mes = int(mes_raw) if mes_raw else None
                inscripcion_id = request.POST.get('inscripcion_id') or None
                observaciones = request.POST.get('observaciones', '').strip()

                pago = Pago(
                    alumno=alumno,
                    inscripcion_id=inscripcion_id,
                    concepto=concepto,
                    estado=Pago.Estado.APLICADO,
                    anio=anio,
                    mes=mes,
                    monto=monto,
                    medio=medio,
                    registrado_por=request.user,
                    observaciones=observaciones,
                )
                pago.full_clean()
                pago.save()
                messages.success(request, 'Pago registrado correctamente.')
            except Exception as exc:
                messages.error(request, f'No se pudo registrar el pago: {exc}')
            return redirect('panel:pagos_gestion')
    busqueda = (request.GET.get('q') or '').strip()

    pagos = (
        Pago.objects
        .select_related('alumno', 'inscripcion__comision__curso', 'registrado_por')
        .order_by('-fecha_pago', '-creado')[:50]
    )
    inscripciones_activas = (
        Inscripcion.objects
        .filter(estado=Inscripcion.Estado.CONFIRMADA)
        .select_related('alumno', 'comision__curso', 'comision__periodo')
        .order_by('alumno__last_name', 'alumno__first_name')
    )
    pagadas_este_mes_ids = set(
        Pago.objects.filter(
            concepto=Pago.Concepto.MENSUALIDAD,
            estado=Pago.Estado.APLICADO,
            anio=hoy.year,
            mes=hoy.month,
            inscripcion__isnull=False,
        ).values_list('inscripcion_id', flat=True)
    )

    resultados_busqueda = []
    if busqueda:
        alumnos_match = (
            Usuario.objects
            .filter(rol=Usuario.Rol.ALUMNO)
            .filter(
                Q(first_name__icontains=busqueda)
                | Q(last_name__icontains=busqueda)
                | Q(email__icontains=busqueda)
            )
            .order_by('last_name', 'first_name', 'email')[:15]
        )
        for alu in alumnos_match:
            inscs_alu = [i for i in inscripciones_activas if i.alumno_id == alu.pk]
            pendientes_alu = [i for i in inscs_alu if i.pk not in pagadas_este_mes_ids]
            pagos_alu = list(
                Pago.objects
                .filter(alumno=alu)
                .select_related('inscripcion__comision__curso')
                .order_by('-fecha_pago', '-creado')
            )
            resultados_busqueda.append({
                'alumno': alu,
                'inscripciones': inscs_alu,
                'pendientes_mes': pendientes_alu,
                'pagos': pagos_alu,
            })

    return render(request, 'panel/pagos_gestion.html', {
        'hoy': hoy,
        'pagos': pagos,
        'ultimos_pagos': pagos,
        'alumnos': Usuario.objects.filter(rol=Usuario.Rol.ALUMNO).order_by('last_name', 'first_name', 'email'),
        'inscripciones_activas': inscripciones_activas,
        'busqueda': busqueda,
        'resultados_busqueda': resultados_busqueda,
        'en_mora': hoy.day > 20,
    })


@solo_admin
def estadisticas(request):
    hoy = timezone.localdate()

    alumnos_activos = (
        Usuario.objects
        .filter(rol=Usuario.Rol.ALUMNO, inscripciones__estado=Inscripcion.Estado.CONFIRMADA)
        .distinct()
        .count()
    )
    matriculas_qs = Pago.objects.filter(
        concepto=Pago.Concepto.MATRICULA,
        estado=Pago.Estado.APLICADO,
        anio=hoy.year,
    )
    mensualidades_qs = Pago.objects.filter(
        concepto=Pago.Concepto.MENSUALIDAD,
        estado=Pago.Estado.APLICADO,
        anio=hoy.year,
        mes=hoy.month,
    )
    comisiones_ocupacion = (
        Comision.objects
        .select_related('curso', 'periodo')
        .annotate(
            ocupados=Count('inscripciones', filter=Q(inscripciones__estado=Inscripcion.Estado.CONFIRMADA))
        )
        .order_by('curso__nombre', 'periodo__inicio_cursada')
    )

    return render(request, 'panel/estadisticas.html', {
        'alumnos_activos': alumnos_activos,
        'matriculas_cobradas': matriculas_qs.count(),
        'recaudacion_matriculas': matriculas_qs.aggregate(total=Sum('monto'))['total'] or 0,
        'mensualidades_mes': mensualidades_qs.count(),
        'recaudacion_mes': mensualidades_qs.aggregate(total=Sum('monto'))['total'] or 0,
        'comisiones_ocupacion': comisiones_ocupacion,
    })


@solo_admin
def academica(request):
    anio_actual = timezone.localdate().year
    tab = request.GET.get('tab', 'cursos')

    curso_edit = get_object_or_404(Curso, pk=request.GET['editar_curso']) if request.GET.get('editar_curso') else None
    comision_edit = get_object_or_404(Comision, pk=request.GET['editar_comision']) if request.GET.get('editar_comision') else None
    tarifa_edit = get_object_or_404(Tarifa, pk=request.GET['editar_tarifa']) if request.GET.get('editar_tarifa') else None
    periodo_edit = get_object_or_404(Periodo, pk=request.GET['editar_periodo']) if request.GET.get('editar_periodo') else None

    curso_form = CursoForm(instance=curso_edit)
    comision_form = ComisionForm(instance=comision_edit)
    tarifa_form = TarifaForm(instance=tarifa_edit, initial={'anio': anio_actual, 'dia_desde': 1, 'dia_hasta': 10})
    matricula_form = MatriculaForm(initial={'anio': anio_actual})
    periodo_form = PeriodoForm(instance=periodo_edit)
    disciplina_form = DisciplinaForm()

    if request.method == 'POST':
        accion = request.POST.get('accion')

        try:
            if accion == 'guardar_curso':
                tab = 'cursos'
                pk = request.POST.get('curso_id')
                instancia = get_object_or_404(Curso, pk=pk) if pk else None
                curso_form = CursoForm(request.POST, request.FILES, instance=instancia)
                if curso_form.is_valid():
                    c = curso_form.save()
                    messages.success(request, f'Curso "{c.nombre}" guardado correctamente.')
                    return redirect('/panel/academica/?tab=cursos')

            elif accion == 'toggle_curso':
                c = get_object_or_404(Curso, pk=request.POST.get('curso_id'))
                c.activo = not c.activo
                c.save(update_fields=['activo'])
                estado = 'activado' if c.activo else 'pausado'
                messages.success(request, f'Curso "{c.nombre}" {estado}.')
                return redirect('/panel/academica/?tab=cursos')

            elif accion == 'guardar_comision':
                tab = 'cursos'
                pk = request.POST.get('comision_id')
                instancia = get_object_or_404(Comision, pk=pk) if pk else None
                comision_form = ComisionForm(request.POST, instance=instancia)
                if comision_form.is_valid():
                    com = comision_form.save()
                    messages.success(request, f'Comisión "{com}" guardada.')
                    return redirect('/panel/academica/?tab=cursos')

            elif accion == 'eliminar_comision':
                com = get_object_or_404(Comision, pk=request.POST.get('comision_id'))
                if com.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).exists():
                    messages.error(request, 'No podés eliminar una comisión con alumnos inscriptos confirmados.')
                else:
                    com.delete()
                    messages.success(request, 'Comisión eliminada.')
                return redirect('/panel/academica/?tab=cursos')

            elif accion == 'guardar_tarifa':
                tab = 'tarifas'
                pk = request.POST.get('tarifa_id')
                instancia = get_object_or_404(Tarifa, pk=pk) if pk else None
                tarifa_form = TarifaForm(request.POST, instance=instancia)
                if tarifa_form.is_valid():
                    tarifa_form.save()
                    messages.success(request, 'Tarifa guardada correctamente.')
                    return redirect('/panel/academica/?tab=tarifas')

            elif accion == 'eliminar_tarifa':
                tar = get_object_or_404(Tarifa, pk=request.POST.get('tarifa_id'))
                tar.delete()
                messages.success(request, 'Tarifa eliminada.')
                return redirect('/panel/academica/?tab=tarifas')

            elif accion == 'ajuste_masivo_tarifas':
                tab = 'tarifas'
                anio_obj = int(request.POST.get('anio_ajuste', anio_actual))
                porcentaje = float(request.POST.get('porcentaje', 0))
                if porcentaje != 0:
                    tarifas_qs = Tarifa.objects.filter(anio=anio_obj, monto__isnull=False)
                    actualizadas = 0
                    for t in tarifas_qs:
                        nuevo = round((t.monto * (1 + porcentaje / 100)) / 100) * 100
                        t.monto = max(0, int(nuevo))
                        t.save(update_fields=['monto'])
                        actualizadas += 1
                    messages.success(
                        request,
                        f'Se actualizaron {actualizadas} tarifas de {anio_obj} ({porcentaje:+.1f}%, redondeado a $100).',
                    )
                return redirect('/panel/academica/?tab=tarifas')

            elif accion == 'guardar_matricula':
                tab = 'tarifas'
                anio_m = int(request.POST.get('anio', anio_actual))
                monto_m = int(request.POST.get('monto', 22500))
                Matricula.objects.update_or_create(anio=anio_m, defaults={'monto': monto_m})
                messages.success(request, f'Matrícula {anio_m} actualizada a ${monto_m:,}.'.replace(',', '.'))
                return redirect('/panel/academica/?tab=tarifas')

            elif accion == 'guardar_periodo':
                tab = 'periodos'
                pk = request.POST.get('periodo_id')
                instancia = get_object_or_404(Periodo, pk=pk) if pk else None
                periodo_form = PeriodoForm(request.POST, instance=instancia)
                if periodo_form.is_valid():
                    p = periodo_form.save()
                    messages.success(request, f'Período "{p.nombre}" guardado.')
                    return redirect('/panel/academica/?tab=periodos')

            elif accion == 'guardar_disciplina':
                tab = 'periodos'
                disciplina_form = DisciplinaForm(request.POST)
                if disciplina_form.is_valid():
                    d = disciplina_form.save()
                    messages.success(request, f'Disciplina "{d.nombre}" creada.')
                    return redirect('/panel/academica/?tab=periodos')

        except IntegrityError:
            messages.error(request, 'Ya existe un registro duplicado con esos mismos datos.')

    cursos = Curso.objects.select_related('disciplina').prefetch_related('comisiones__periodo').all()
    conteo_inscriptos = dict(
        Inscripcion.objects.filter(estado=Inscripcion.Estado.CONFIRMADA)
        .values('comision_id')
        .annotate(total=Count('id'))
        .values_list('comision_id', 'total')
    )
    for curso in cursos:
        for com in curso.comisiones.all():
            com.inscriptos_count = conteo_inscriptos.get(com.id, 0)

    tarifas = Tarifa.objects.select_related('curso', 'curso__disciplina').order_by('-anio', 'curso__nombre', 'dia_desde')
    matriculas = Matricula.objects.order_by('-anio')
    periodos = Periodo.objects.annotate(cant_comisiones=Count('comisiones')).order_by('-inicio_cursada')
    disciplinas = Disciplina.objects.annotate(cant_cursos=Count('cursos')).order_by('nombre')

    return render(request, 'panel/academica.html', {
        'tab': tab,
        'anio_actual': anio_actual,
        'cursos': cursos,
        'tarifas': tarifas,
        'matriculas': matriculas,
        'periodos': periodos,
        'disciplinas': disciplinas,
        'curso_edit': curso_edit,
        'comision_edit': comision_edit,
        'tarifa_edit': tarifa_edit,
        'periodo_edit': periodo_edit,
        'curso_form': curso_form,
        'comision_form': comision_form,
        'tarifa_form': tarifa_form,
        'matricula_form': matricula_form,
        'periodo_form': periodo_form,
        'disciplina_form': disciplina_form,
    })