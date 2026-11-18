from django.contrib.auth.views import LoginView
from django.urls import path

from accounts.forms import AdminLoginForm

from . import views

app_name = 'panel'

urlpatterns = [
    path('ingreso/', LoginView.as_view(
        template_name='panel/ingreso.html',
        authentication_form=AdminLoginForm,
        next_page='panel:inicio',
    ), name='ingreso'),
    path('asistencia/', views.asistencia_nueva, name='asistencia_nueva'),
    path('asistencia/sesion/<int:sesion_id>/', views.asistencia_sesion, name='asistencia_sesion'),
    path('asistencia/sesion/<int:sesion_id>/qr.png', views.qr_png, name='qr_png'),
    path('asistencia/sesion/<int:sesion_id>/asistentes.json', views.asistentes_json, name='asistentes_json'),
    path('', views.inicio, name='inicio'),
]