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

    # Inicio simplificado
    path('', views.inicio, name='inicio'),

    # Asistencias (QR + Manual)
    path('asistencia/', views.asistencia_nueva, name='asistencia_nueva'),
    path('asistencia/sesion/<int:sesion_id>/', views.asistencia_sesion, name='asistencia_sesion'),
    path('asistencia/sesion/<int:sesion_id>/qr.png', views.qr_png, name='qr_png'),
    path('asistencia/sesion/<int:sesion_id>/asistentes.json', views.asistentes_json, name='asistentes_json'),
    path('asistencia/sesion/<int:sesion_id>/manual/<int:alumno_id>/', views.asistencia_manual, name='asistencia_manual'),

    # Nuevas secciones del menú lateral
    path('alumnos/', views.alumnos_cursos, name='alumnos_cursos'),
    path('pagos/', views.pagos_gestion, name='pagos_gestion'),
    path('estadisticas/', views.estadisticas, name='estadisticas'),
    path('academica/', views.academica, name='academica'),
]