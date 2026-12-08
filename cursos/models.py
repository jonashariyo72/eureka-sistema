from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import uuid
from django.templatetags.static import static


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
    imagen = models.ImageField(
            upload_to='cursos/',
            blank=True,
            null=True,
            help_text='Imagen del curso (PNG, JPG, JPEG, WEBP).',
        )
    activo = models.BooleanField(default=True)
    descripcion = models.TextField(blank=True, help_text='Qué es el curso, para quién es.')
    que_aprenderas = models.TextField(blank=True, help_text='Un punto por línea.')
    plan_de_estudio = models.FileField(
        upload_to='planes/', blank=True, null=True,
        help_text='PDF con el plan de estudio del curso.',
    )

    edad_minima = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Aviso informativo. No bloquea la inscripción.',
    )
    edad_maxima = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Solo para propuestas con rango etario, como Canto Kids.',
    )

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

    @property
    def imagen_url(self):
        if not self.imagen:
            return static('img/fotos/eureka-acceso.jpg')
        nombre = str(self.imagen).lstrip('/')
        if nombre.startswith('cursos/'):
            try:
                url = self.imagen.url
                # Evita que el navegador muestre una versión vieja si se reemplaza el archivo
                try:
                    mtime = int(self.imagen.storage.get_modified_time(self.imagen.name).timestamp())
                    return f'{url}?v={mtime}'
                except Exception:
                    return url
            except Exception:
                return ''
        if nombre.startswith('static/'):
            nombre = nombre[len('static/'):]
        return static(nombre)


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

class Pago(models.Model):
    class Concepto(models.TextChoices):
        MATRICULA = 'MAT', 'Matrícula'
        MENSUALIDAD = 'MEN', 'Mensualidad'

    class Medio(models.TextChoices):
        MERCADO_PAGO = 'MP', 'Mercado Pago'
        EFECTIVO = 'EFE', 'Efectivo'
        TRANSFERENCIA = 'TRA', 'Transferencia'

    class Estado(models.TextChoices):
        APLICADO = 'APL', 'Aplicado'
        REVISION = 'REV', 'Pago aprobado - revisar cupo'
        REEMBOLSO_PENDIENTE = 'RPE', 'Reembolso pendiente'
        REEMBOLSADO = 'REM', 'Reembolsado'

    alumno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='pagos',
    )
    inscripcion = models.ForeignKey(
        'Inscripcion',
        on_delete=models.PROTECT,
        related_name='pagos',
        null=True,
        blank=True,
    )
    reserva = models.ForeignKey(
        'ReservaCupo',
        on_delete=models.PROTECT,
        related_name='pagos',
        null=True,
        blank=True,
    )
    concepto = models.CharField(max_length=3, choices=Concepto.choices)
    estado = models.CharField(
        max_length=3,
        choices=Estado.choices,
        default=Estado.APLICADO,
    )
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text='Solo para mensualidades: 1 a 12.',
    )
    monto = models.PositiveIntegerField()
    medio = models.CharField(max_length=3, choices=Medio.choices)
    fecha_pago = models.DateField(default=timezone.localdate)
    referencia_mp = models.CharField(
        max_length=80,
        unique=True,
        null=True,
        blank=True,
        help_text='ID del pago de Mercado Pago, cuando corresponda.',
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='pagos_registrados',
        null=True,
        blank=True,
    )
    observaciones = models.CharField(max_length=250, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_pago', '-creado']
        constraints = [
            models.UniqueConstraint(
                fields=['alumno', 'anio'],
                condition=models.Q(concepto='MAT', estado='APL'),
                name='una_matricula_por_alumno_y_anio',
            ),
            models.UniqueConstraint(
                fields=['inscripcion', 'anio', 'mes'],
                condition=models.Q(concepto='MEN'),
                name='una_mensualidad_por_inscripcion_mes',
            ),
        ]

    def __str__(self):
        return f'{self.get_concepto_display()} · {self.alumno} · {pesos(self.monto)}'

    def clean(self):
        errores = {}

        if self.concepto == self.Concepto.MENSUALIDAD:
            if not self.inscripcion_id:
                errores['inscripcion'] = 'Una mensualidad debe pertenecer a una inscripción.'
            if not self.mes or not 1 <= self.mes <= 12:
                errores['mes'] = 'Indicá un mes entre 1 y 12.'

        if self.concepto == self.Concepto.MATRICULA and self.mes:
            errores['mes'] = 'La matrícula no lleva mes.'

        if (
            self.inscripcion_id
            and self.alumno_id
            and self.inscripcion.alumno_id != self.alumno_id
        ):
            errores['alumno'] = 'El alumno debe coincidir con la inscripción elegida.'

        if errores:
            from django.core.exceptions import ValidationError
            raise ValidationError(errores)

    @property
    def monto_formateado(self):
        return pesos(self.monto)


class Inscripcion(models.Model):
    class Estado(models.TextChoices):
        CONFIRMADA = 'CON', 'Confirmada'
        CANCELADA = 'CAN', 'Dada de baja'

    class Origen(models.TextChoices):
        WEB = 'WEB', 'Web'
        ADMIN = 'ADM', 'Cargada por administración'

    alumno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='inscripciones')
    comision = models.ForeignKey(Comision, on_delete=models.PROTECT, related_name='inscripciones')
    estado = models.CharField(max_length=3, choices=Estado.choices, default=Estado.CANCELADA)
    origen = models.CharField(max_length=3, choices=Origen.choices, default=Origen.WEB)
    creada = models.DateTimeField(auto_now_add=True)
    forzada = models.BooleanField(default=False, help_text='Se cargó superando el cupo desde el panel')
    notas = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['creada']
        constraints = [
            models.UniqueConstraint(
                fields=['alumno', 'comision'],
                condition=models.Q(estado='CON'),
                name='una_inscripcion_activa_por_comision',
            ),
        ]

    def __str__(self):
        return f'{self.alumno} · {self.comision} · {self.get_estado_display()}'

    @property
    def activa(self):
        return self.estado == self.Estado.CONFIRMADA

class ReservaCupo(models.Model):
    class Estado(models.TextChoices):
        ACTIVA = 'ACT', 'Activa'
        CONFIRMADA = 'CON', 'Confirmada'
        VENCIDA = 'VEN', 'Vencida'
        CANCELADA = 'CAN', 'Cancelada'

    alumno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reservas_cupo',
    )
    comision = models.ForeignKey(
        Comision,
        on_delete=models.PROTECT,
        related_name='reservas_cupo',
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    monto = models.PositiveIntegerField()
    estado = models.CharField(
        max_length=3,
        choices=Estado.choices,
        default=Estado.ACTIVA,
    )
    creada = models.DateTimeField(auto_now_add=True)
    vence_en = models.DateTimeField()

    class Meta:
        ordering = ['-creada']
        indexes = [
            models.Index(fields=['comision', 'estado', 'vence_en']),
        ]

    def __str__(self):
        return f'{self.alumno} · {self.comision} · {self.get_estado_display()}'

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