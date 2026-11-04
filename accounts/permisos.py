from functools import wraps
from urllib.parse import quote

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse


def es_admin(user):
    return user.is_authenticated and user.rol == 'ADMIN'


def solo_admin(view):
    """Administradores y profesores. Sin sesión va al acceso del equipo; los alumnos reciben 403."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('panel:ingreso')}?next={quote(request.get_full_path())}")
        if not es_admin(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper