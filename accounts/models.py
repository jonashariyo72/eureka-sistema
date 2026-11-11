from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
import secrets
from django.conf import settings


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError('El email es obligatorio')
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('rol', 'ADMIN')
        return self.create_user(email, password, **extra)


class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        ALUMNO = 'ALUMNO', 'Alumno'
        ADMIN = 'ADMIN', 'Administrador'

    username = None
    email = models.EmailField('email', unique=True)
    dni = models.CharField('DNI', max_length=10, unique=True, null=True, blank=True)
    telefono = models.CharField('teléfono', max_length=30, blank=True)
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.ALUMNO)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = UsuarioManager()

    def __str__(self):
        return self.get_full_name() or self.email

def _codigo_clave():
    return secrets.token_hex(3).upper()


class ClaveMatricula(models.Model):
    """Permite a un alumno existente no pagar la matrícula. Es de uso único."""
    codigo = models.CharField('código', max_length=12, unique=True, default=_codigo_clave)
    usada_por = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='clave_matricula',
        verbose_name='usada por',
    )
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada']
        verbose_name = 'clave de matrícula'
        verbose_name_plural = 'claves de matrícula'

    def __str__(self):
        return self.codigo