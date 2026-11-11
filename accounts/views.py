from django.contrib.auth import login
from django.shortcuts import redirect, render
from .emails import enviar_bienvenida
from .forms import RegistroAlumnoForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.views.decorators.http import require_POST
from .models import ClaveMatricula


def registro(request):
    if request.user.is_authenticated:
        return redirect('portal:mi_cuenta')

    if request.method == 'POST':
        form = RegistroAlumnoForm(request.POST)
        if form.is_valid():
            user = form.save()
            if form.is_valid():
                user = form.save()
                enviar_bienvenida(user)
                login(request, user)
                return redirect('portal:mi_cuenta')
            login(request, user)
            return redirect('portal:mi_cuenta')
    else:
        form = RegistroAlumnoForm()

    return render(request, 'accounts/registro.html', {'form': form})

@login_required
@require_POST
def canjear_clave(request):
    codigo = request.POST.get('codigo', '').strip().upper()

    with transaction.atomic():
        if ClaveMatricula.objects.filter(usada_por=request.user).exists():
            messages.info(request, 'Ya tenés tu matrícula exenta.')
            return redirect('portal:mi_cuenta')

        clave = (ClaveMatricula.objects.select_for_update()
                 .filter(codigo=codigo, usada_por__isnull=True).first())
        if clave is None:
            messages.error(request, 'La clave no es válida o ya fue usada.')
        else:
            clave.usada_por = request.user
            clave.save(update_fields=['usada_por'])
            messages.success(request, '¡Listo! Tu matrícula quedó exenta por ser alumno de Eureka.')

    return redirect('portal:mi_cuenta')