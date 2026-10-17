from django.urls import path
from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.home, name='home'),
    path('cursos/', views.cursos, name='cursos'),
    path('turnos/', views.turnos, name='turnos'),
    path('mi-cuenta/', views.mi_cuenta, name='mi_cuenta'),
]