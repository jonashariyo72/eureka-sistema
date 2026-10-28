from django.db import models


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

    class Meta:
        ordering = ['disciplina__nombre', 'nombre']

    def __str__(self):
        return self.nombre

    def precio_desde(self):
        tarifa = self.tarifas.filter(monto__isnull=False).order_by('monto').first()
        return f'Desde {pesos(tarifa.monto)}' if tarifa else 'A confirmar'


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


class Matricula(models.Model):
    anio = models.PositiveSmallIntegerField(unique=True)
    monto = models.PositiveIntegerField(default=22500)

    def __str__(self):
        return f'Matrícula {self.anio}: {pesos(self.monto)}'