import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .asistencia import registrar_asistencia
from .inscripcion import (
    CursoCompleto,
    YaInscripto,
    cancelar_reserva,
    confirmar_lugar,
    hay_cupo,
    inscripcion_activa,
    lugares_ocupados,
    monto_matricula,
    reservar_cupo_para_pago,
)
from .mercadopago import confirmar_pago, crear_preferencia
from .models import Comision, Curso, Inscripcion, Matricula, Pago

logger = logging.getLogger(__name__)


def detalle(request, curso_id):
    curso = get_object_or_404(Curso.objects.select_related('disciplina'), pk=curso_id, activo=True)
    hoy = timezone.localdate()

    comisiones = curso.comisiones.select_related('periodo').order_by('periodo__inicio_cursada', 'dia_hora')
    abiertas = [c for c in comisiones if c.periodo.inscripcion_desde <= hoy <= c.periodo.inscripcion_hasta]
    opciones = [{'comision': c, 'libres': max(c.cupo - lugares_ocupados(c), 0)} for c in abiertas]

    periodos = sorted({c.periodo for c in comisiones}, key=lambda p: p.inicio_cursada)
    matricula = Matricula.objects.order_by('-anio').first()

    # Estado general del curso para el encabezado y el panel Anotarte
    total_libres = sum(op['libres'] for op in opciones)
    if not abiertas:
        estado_cupo = 'proximamente' if comisiones else 'proximamente'
    elif total_libres == 0:
        estado_cupo = 'completo'
    elif total_libres <= 3:
        estado_cupo = 'ultimo'
    else:
        estado_cupo = 'disponible'

    return render(request, 'cursos/detalle.html', {
        'curso': curso,
        'que_aprenderas': [linea.strip() for linea in curso.que_aprenderas.splitlines() if linea.strip()],
        'periodos': periodos,
        'tarifas': curso.tarifas.order_by('anio', 'dia_desde', 'medio'),
        'opciones': opciones,
        'matricula': matricula.monto if matricula else 0,
    })


@login_required
def anotarse(request, curso_id):
    curso = get_object_or_404(Curso, pk=curso_id, activo=True)
    if request.method != 'POST':
        return redirect('cursos:detalle', curso_id=curso.pk)

    comision = get_object_or_404(Comision, pk=request.POST.get('comision'), curso=curso)
    periodo = comision.periodo
    hoy = timezone.localdate()
    if not (periodo.inscripcion_desde <= hoy <= periodo.inscripcion_hasta):
        messages.error(request, 'La inscripción a ese periodo no está abierta.')
        return redirect('cursos:detalle', curso_id=curso.pk)

    if inscripcion_activa(request.user, comision):
        messages.info(request, 'Ya tenés tu lugar confirmado en esta comisión.')
        return redirect('portal:mi_cuenta')

    # Sin cupo, el curso figura como completo: no se cobra nada
    if not hay_cupo(comision):
        messages.warning(request, f'El curso está completo en {periodo.nombre}. No hay lugares disponibles.')
        return redirect('cursos:detalle', curso_id=curso.pk)

    monto = monto_matricula(request.user, periodo)

    if monto == 0:
        try:
            confirmar_lugar(request.user, comision, notas='Sin matrícula: continúa o exento')
        except CursoCompleto:
            messages.warning(request, 'El curso se completó mientras confirmabas.')
            return redirect('cursos:detalle', curso_id=curso.pk)

        messages.success(request, f'Tu lugar en {curso.nombre} está confirmado.')
        return redirect('portal:mi_cuenta')

    try:
        reserva = reservar_cupo_para_pago(request.user, comision, monto)
        url_pago = crear_preferencia(reserva)
    except YaInscripto:
        messages.info(request, 'Ya tenés tu lugar confirmado en esta comisión.')
        return redirect('portal:mi_cuenta')
    except CursoCompleto:
        messages.warning(request, 'El curso se completó mientras iniciabas el pago.')
        return redirect('cursos:detalle', curso_id=curso.pk)
    except Exception:
        logger.exception('Error al crear la preferencia de Mercado Pago')
        if 'reserva' in locals():
            cancelar_reserva(reserva)
        messages.error(request, 'No pudimos iniciar el pago. No se realizó ningún cobro.')
        return redirect('cursos:detalle', curso_id=curso.pk)

    return redirect(url_pago)


def pago_retorno(request):
    payment_id = request.GET.get('payment_id') or request.GET.get('collection_id')
    estado_pago = request.GET.get('status') or request.GET.get('collection_status')
    pago = None

    if payment_id and estado_pago == 'approved':
        try:
            pago = confirmar_pago(payment_id)
        except Exception:
            logger.exception('Error al confirmar el pago %s', payment_id)

    if pago and pago.estado == Pago.Estado.APLICADO and pago.inscripcion:
        return render(request, 'cursos/pago_exitoso.html', {
            'inscripcion': pago.inscripcion,
        })

    if pago and pago.estado in (
        Pago.Estado.REEMBOLSO_PENDIENTE,
        Pago.Estado.REEMBOLSADO,
    ):
        messages.error(
            request,
            'El lugar venció antes de terminar el pago. El sistema inició el reintegro automático.',
        )
    elif estado_pago == 'failure':
        messages.error(request, 'El pago no fue aprobado. Podés intentarlo nuevamente.')
    else:
        messages.info(request, 'El pago no se completó. Podés volver a intentarlo.')

    return redirect('portal:mi_cuenta')


@csrf_exempt
def pago_webhook(request):
    """Mercado Pago avisa acá cuando cambia el estado de un pago."""
    if request.method != 'POST':
        return HttpResponse(status=405)

    try:
        datos = json.loads(request.body or b'{}')
    except ValueError:
        datos = {}

    tipo = request.GET.get('topic') or request.GET.get('type') or datos.get('type')
    payment_id = (
        (datos.get('data') or {}).get('id')
        or request.GET.get('data.id')
        or request.GET.get('id')
    )
    if tipo == 'payment' and payment_id:
        try:
            confirmar_pago(str(payment_id))
        except Exception:
            logger.exception('Error en webhook de pago %s', payment_id)

    return HttpResponse(status=200)


@login_required
def asistencia_qr(request, token):
    """Página que abre el celular al escanear. Registra la asistencia con JavaScript."""
    return render(request, 'cursos/asistencia_qr.html', {'token': token})


@login_required
@require_POST
def asistencia_registrar(request, token):
    return JsonResponse(registrar_asistencia(request.user, token))