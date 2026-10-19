from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import RegistroAlumnoForm


def registro(request):
    if request.user.is_authenticated:
        return redirect('portal:mi_cuenta')

    if request.method == 'POST':
        form = RegistroAlumnoForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('portal:mi_cuenta')
    else:
        form = RegistroAlumnoForm()

    return render(request, 'accounts/registro.html', {'form': form})