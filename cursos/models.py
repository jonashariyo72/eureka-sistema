from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


def pesos(monto):
    return f"${monto:,}".replace(',', '.')


class Disciplina(models.Model):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Periodo(models.Model):
    class Tipo(models.TextChoices):
        TRIMESTRE = 'TRI', 'Trimestre'
        BIMESTRE = 'BIM', 'Bimestre / ciclo'
        ANUAL = 'ANU', 'Anual'

    nombre = models.CharField(max_length=80, unique=True)
    tipo = models.CharField(max_length=3, choices=Tipo.choices)
    inicio_cursada = models.DateField()
    fin_cursada = models.DateField()
    inscripcion_desde = models.DateField()
    inscripcion_hasta = models.DateField()

    class Meta:
        ordering = ['inicio_cursada']

    def __str__(self):
        return self.nombre


class Curso(models.Model):
    disciplina = models.ForeignKey(Disciplina, on_delete=models.PROTECT, related_name='cursos')
    nombre = models.CharField(max_length=120)
    nivel = models.CharField(max_length=40, blank=True)
    estilo = models.CharField(max_length=60, blank=True)
    duracion = models.CharField(max_length=60, blank=True)
    individual = models.BooleanField(default=False)
    imagen = models.CharField(
        max_length=200, default='img/fotos/eureka-equipo.jpg',
        help_text='Ruta dentro de static, por ejemplo img/fotos/eureka-dj-mezcla.jpg',
    )
    activo = models.BooleanField(default=True)
    descripcion = models.TextField(blank=True, help_text='Qué es el curso, para quién es.')
    que_aprenderas = models.TextField(blank=True, help_text='Un punto por línea.')
    
    class Meta:
        ordering = ['disciplina__nombre', 'nombre']

    def __str__(self):
        return self.nombre

    def precio_desde(self):
        tarifa = self.tarifas.filter(monto__isnull=False).order_by('monto').first()
        return f'Desde {pesos(tarifa.monto)}' if tarifa else 'A confirmar'
    
    @property
    def lineas_aprendizaje(self):
        return [linea.strip() for linea in self.que_aprenderas.splitlines() if linea.strip()]


class Comision(models.Model):
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='comisiones')
    periodo = models.ForeignKey(Periodo, on_delete=models.PROTECT, related_name='comisiones')
    dia_hora = models.CharField(max_length=80, default='A confirmar')
    cupo = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['curso', 'periodo', 'dia_hora'], name='comision_unica'),
        ]

    def __str__(self):
        return f'{self.curso} · {self.periodo} · {self.dia_hora}'


class Tarifa(models.Model):
    class Medio(models.TextChoices):
        EFECTIVO = 'EFE', 'Efectivo'
        TRANSFERENCIA = 'TRA', 'Transferencia / online'

    curso = models.ForeignKey(Curso, on_delete=models.CASCADE, related_name='tarifas')
    anio = models.PositiveSmallIntegerField()
    dia_desde = models.PositiveSmallIntegerField()
    dia_hasta = models.PositiveSmallIntegerField()
    medio = models.CharField(
        max_length=3, choices=Medio.choices, blank=True,
        help_text='Vacío = vale con cualquier medio de pago',
    )
    # Nulo = "a confirmar". Nunca usar 0 para eso.
    monto = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ['curso', 'anio', 'dia_desde']
        constraints = [
            models.UniqueConstraint(
                fields=['curso', 'anio', 'dia_desde', 'dia_hasta', 'medio'],
                name='tarifa_unica_por_tramo',
            ),
        ]

    def __str__(self):
        return f'{self.curso} · día {self.dia_desde}-{self.dia_hasta} · {self.get_medio_display() if self.medio else "general"}'

    @property
    def monto_formateado(self):
        return pesos(self.monto) if self.monto is not None else 'A confirmar'


class Matricula(models.Model):
    anio = models.PositiveSmallIntegerField(unique=True)
    monto = models.PositiveIntegerField(default=22500)

    def __str__(self):
        return f'Matrícula {self.anio}: {pesos(self.monto)}'
    
    @property
    def monto_formateado(self):
        return pesos(self.monto)


class Inscripcion(models.Model):
    class Estado(models.TextChoices):
        RESERVADA = 'RES', 'Reservada (pendiente de pago)'
        CONFIRMADA = 'CON', 'Confirmada'
        ESPERA = 'ESP', 'Lista de espera'
        CANCELADA = 'CAN', 'Cancelada'
        VENCIDA = 'VEN', 'Vencida (no pagó a tiempo)'

    class Origen(models.TextChoices):
        WEB = 'WEB', 'Web'
        ADMIN = 'ADM', 'Cargada por administración'

    alumno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='inscripciones')
    comision = models.ForeignKey(Comision, on_delete=models.PROTECT, related_name='inscripciones')
    estado = models.CharField(max_length=3, choices=Estado.choices, default=Estado.RESERVADA)
    origen = models.CharField(max_length=3, choices=Origen.choices, default=Origen.WEB)
    creada = models.DateTimeField(auto_now_add=True)
    vence_en = models.DateTimeField(null=True, blank=True, help_text='Solo para reservas pendientes de pago')
    forzada = models.BooleanField(default=False, help_text='Se cargó superando el cupo desde el panel')
    mp_payment_id = models.CharField(max_length=40, blank=True, help_text='ID del pago en Mercado Pago')
    notas = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['creada']
        constraints = [
            # Un alumno no puede tener dos inscripciones activas en la misma comisión
            models.UniqueConstraint(
                fields=['alumno', 'comision'],
                condition=models.Q(estado__in=['RES', 'CON', 'ESP']),
                name='una_inscripcion_activa_por_comision',
            ),
        ]

    def __str__(self):
        return f'{self.alumno} · {self.comision} · {self.get_estado_display()}'

    @property
    def activa(self):
        return self.estado in (self.Estado.RESERVADA, self.Estado.CONFIRMADA, self.Estado.ESPERA)

class SesionClase(models.Model):
    comision = models.ForeignKey(Comision, on_delete=models.CASCADE, related_name='sesiones')
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    activa = models.BooleanField(default=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-hora_inicio']
        constraints = [
            models.UniqueConstraint(fields=['comision', 'fecha', 'hora_inicio'], name='sesion_unica'),
        ]

    def __str__(self):
        return f'{self.comision} · {self.fecha:%d/%m} {self.hora_inicio:%H:%M}'


class Asistencia(models.Model):
    class Metodo(models.TextChoices):
        QR = 'QR', 'Escaneo de QR'
        MANUAL = 'MAN', 'Cargada por administración'

    sesion = models.ForeignKey(SesionClase, on_delete=models.CASCADE, related_name='asistencias')
    alumno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='asistencias')
    metodo = models.CharField(max_length=3, choices=Metodo.choices, default=Metodo.QR)
    registrada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['registrada']
        constraints = [
            models.UniqueConstraint(fields=['sesion', 'alumno'], name='asistencia_unica_por_sesion'),
        ]

    def __str__(self):
        return f'{self.alumno} · {self.sesion}'