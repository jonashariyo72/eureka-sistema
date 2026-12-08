from django.urls import path
from . import views

app_name = 'cursos'

urlpatterns = [
    path('<int:curso_id>/', views.detalle, name='detalle'),
    path('<int:curso_id>/anotarme/', views.anotarse, name='anotarse'),
    path('pago/retorno/', views.pago_retorno, name='pago_retorno'),
    path('pago/webhook/', views.pago_webhook, name='pago_webhook'),
    path('asistencia/qr/<str:token>/', views.asistencia_qr, name='asistencia_qr'),
    path('asistencia/qr/<str:token>/registrar/', views.asistencia_registrar, name='asistencia_registrar'),
    path('cuota/pagar/', views.pagar_cuota, name='pagar_cuota'),
]
