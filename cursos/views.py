import json
import logging
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .asistencia import registrar_asistencia
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .inscripcion import YaInscripto, inscribir, lugares_ocupados, monto_matricula
from .mercadopago import confirmar_pago, crear_preferencia
from .models import Comision, Curso, Inscripcion, Matricula

logger = logging.getLogger(__name__)


def detalle(request, curso_id):
    curso = get_object_or_404(Curso.objects.select_related('disciplina'), pk=curso_id, activo=True)
    hoy = timezone.localdate()

    comisiones = curso.comisiones.select_related('periodo').order_by('periodo__inicio_cursada', 'dia_hora')
    abiertas = [c for c in comisiones if c.periodo.inscripcion_desde <= hoy <= c.periodo.inscripcion_hasta]
    opciones = [{'comision': c, 'libres': max(c.cupo - lugares_ocupados(c), 0)} for c in abiertas]

    periodos = sorted({c.periodo for c in comisiones}, key=lambda p: p.inicio_cursada)
    matricula = Matricula.objects.order_by('-anio').first()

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

    try:
        inscripcion = inscribir(alumno=request.user, comision=comision, origen=Inscripcion.Origen.WEB)
    except YaInscripto as error:
        messages.error(request, str(error))
        return redirect('cursos:detalle', curso_id=curso.pk)

    if inscripcion.estado == Inscripcion.Estado.ESPERA:
        messages.warning(request, f'No hay lugares en {periodo.nombre}. Quedaste en lista de espera, sin cargo.')
        return redirect('portal:mi_cuenta')

    monto = monto_matricula(request.user, periodo)
    if monto == 0:
        inscripcion.estado = Inscripcion.Estado.CONFIRMADA
        inscripcion.vence_en = None
        inscripcion.save(update_fields=['estado', 'vence_en'])
        messages.success(request, f'Tu lugar en {curso.nombre} está confirmado. Como continuás de un periodo anterior, no pagás matrícula.')
        return redirect('portal:mi_cuenta')

    try:
        url_pago = crear_preferencia(inscripcion, monto)
    except Exception:
        logger.exception('Error al crear la preferencia de Mercado Pago')
        messages.error(request, 'No pudimos conectar con Mercado Pago. Tu lugar quedó reservado 48 horas.')
        return redirect('portal:mi_cuenta')

    return redirect(url_pago)


def pago_retorno(request):
    """A donde vuelve el alumno después de pagar."""
    payment_id = request.GET.get('payment_id')
    inscripcion = None
    if payment_id:
        try:
            inscripcion = confirmar_pago(payment_id)
        except Exception:
            logger.exception('Error al confirmar el pago %s', payment_id)

    if inscripcion and inscripcion.estado == Inscripcion.Estado.CONFIRMADA:
        messages.success(request, '¡Pago recibido! Tu lugar está confirmado.')
    else:
        messages.info(request, 'Estamos verificando tu pago. Si no se confirma en unos minutos, lo revisamos con administración.')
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