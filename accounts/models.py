from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        ALUMNO = 'ALUMNO', 'Alumno'
        ADMIN = 'ADMIN', 'Administrador'

    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.ALUMNO)
    telefono = models.CharField(max_length=30, blank=True)