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
    return f"ERK-{secrets.token_hex(3).upper()}"


class ClaveMatricula(models.Model):
    """Clave única y aleatoria generada por un admin para inscribir a un alumno antiguo en una comisión."""
    curso = models.ForeignKey(
        'cursos.Curso',
        on_delete=models.CASCADE,
        related_name='claves_matricula',
        verbose_name='curso',
        null=True,
        blank=True,
    )
    comision = models.ForeignKey(
        'cursos.Comision',
        on_delete=models.CASCADE,
        related_name='claves_matricula',
        verbose_name='comisión',
        null=True,
        blank=True,
    )
    codigo = models.CharField('código', max_length=20, unique=True, default=_codigo_clave)
    forzada = models.BooleanField('forzada', default=False)
    activa = models.BooleanField('activa', default=True)
    creada = models.DateTimeField(auto_now_add=True)
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='claves_generadas',
    )
    usada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='claves_usadas',
    )
    usada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-creada']
        verbose_name = 'clave de matrícula'
        verbose_name_plural = 'claves de matrícula'

    def __str__(self):
        if self.comision:
            return f'{self.codigo} · {self.comision.curso.nombre} ({self.comision.dia_hora})'
        return f'{self.codigo} ({self.curso.nombre})' if self.curso else self.codigo


class CanjeClaveMatricula(models.Model):
    """Registro histórico de cada alumno que validó una clave."""
    alumno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='claves_canjeadas',
    )
    clave = models.ForeignKey(
        ClaveMatricula,
        on_delete=models.CASCADE,
        related_name='canjes',
    )
    canjeada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-canjeada_en']
        constraints = [
            models.UniqueConstraint(fields=['alumno', 'clave'], name='canje_unico_por_alumno_y_clave'),
        ]

    def __str__(self):
        return f'{self.alumno} · {self.clave}'