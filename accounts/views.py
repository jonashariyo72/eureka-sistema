from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cursos.inscripcion import inscripcion_activa_en_curso_periodo
from cursos.models import Inscripcion

from .emails import enviar_bienvenida, enviar_mail_bienvenida_clave
from .forms import RegistroAlumnoForm
from .models import CanjeClaveMatricula, ClaveMatricula


def registro(request):
    if request.user.is_authenticated:
        return redirect('portal:mi_cuenta')

    if request.method == 'POST':
        form = RegistroAlumnoForm(request.POST)
        if form.is_valid():
            user = form.save()
            enviar_bienvenida(user)
            login(request, user)
            return redirect('portal:mi_cuenta')
    else:
        form = RegistroAlumnoForm()

    return render(request, 'accounts/registro.html', {'form': form})


@login_required
@require_POST
def canjear_clave(request):
    codigo = request.POST.get('codigo', '').strip().upper()
    if not codigo:
        messages.error(request, 'Ingresá una clave.')
        return redirect('portal:mi_cuenta')

    with transaction.atomic():
        clave = (
            ClaveMatricula.objects
            .select_for_update()
            .select_related('curso', 'comision__curso', 'comision__periodo')
            .filter(codigo=codigo, activa=True, usada_por__isnull=True)
            .first()
        )
        if clave is None:
            messages.error(request, 'La clave no es válida o ya fue utilizada.')
            return redirect('portal:mi_cuenta')

        comision = clave.comision
        if comision is None:
            messages.error(request, 'Esta clave no tiene una comisión asignada. Pedile una nueva clave a administración.')
            return redirect('portal:mi_cuenta')

        existente = inscripcion_activa_en_curso_periodo(request.user, comision)
        if existente:
            messages.warning(
                request,
                f'Ya tenés un lugar confirmado en {comision.curso.nombre} ({existente.comision.dia_hora}) para ese período.',
            )
            return redirect('portal:mi_cuenta')

        ocupados = comision.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()
        if ocupados >= comision.cupo and not clave.forzada:
            messages.error(
                request,
                'La comisión asociada a esta clave ya completó su cupo. Comunicate con administración.',
            )
            return redirect('portal:mi_cuenta')

        insc, creada = Inscripcion.objects.get_or_create(
            alumno=request.user,
            comision=comision,
            defaults={
                'estado': Inscripcion.Estado.CONFIRMADA,
                'origen': Inscripcion.Origen.WEB,
                'forzada': clave.forzada,
                'notas': f'Inscripto con clave {clave.codigo}',
            },
        )
        if not creada:
            insc.estado = Inscripcion.Estado.CONFIRMADA
            insc.forzada = clave.forzada
            insc.notas = f'Inscripto con clave {clave.codigo}'
            insc.save(update_fields=['estado', 'forzada', 'notas'])

        clave.activa = False
        clave.usada_por = request.user
        clave.usada_en = timezone.now()
        clave.save(update_fields=['activa', 'usada_por', 'usada_en'])

        CanjeClaveMatricula.objects.get_or_create(alumno=request.user, clave=clave)

        transaction.on_commit(lambda: enviar_mail_bienvenida_clave(request.user, comision))

        messages.success(
            request,
            f'¡Clave aceptada! Quedaste inscripto en {comision.curso.nombre} · {comision.periodo.nombre} ({comision.dia_hora}) sin pagar matrícula.',
        )
    return redirect('portal:mi_cuenta')