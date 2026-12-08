from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from cursos.models import Comision, Curso, Disciplina, Matricula, Periodo, Tarifa

ANIO = 2027

PERIODOS = {
    'tri1': dict(nombre='1er trimestre 2027', tipo=Periodo.Tipo.TRIMESTRE,
                 inicio_cursada=date(2027, 3, 1), fin_cursada=date(2027, 5, 31),
                 inscripcion_desde=date(2026, 11, 16), inscripcion_hasta=date(2027, 2, 26)),
    'tri2': dict(nombre='2do trimestre 2027', tipo=Periodo.Tipo.TRIMESTRE,
                 inicio_cursada=date(2027, 6, 1), fin_cursada=date(2027, 8, 31),
                 inscripcion_desde=date(2027, 4, 15), inscripcion_hasta=date(2027, 5, 28)),
    'tri3': dict(nombre='3er trimestre 2027', tipo=Periodo.Tipo.TRIMESTRE,
                 inicio_cursada=date(2027, 9, 1), fin_cursada=date(2027, 11, 30),
                 inscripcion_desde=date(2027, 7, 15), inscripcion_hasta=date(2027, 8, 27)),
    'anual': dict(nombre='Anual 2027', tipo=Periodo.Tipo.ANUAL,
                  inicio_cursada=date(2027, 3, 1), fin_cursada=date(2027, 12, 15),
                  inscripcion_desde=date(2026, 11, 16), inscripcion_hasta=date(2027, 12, 15)),
}

TRI = ['tri1', 'tri2', 'tri3']
ANU = ['anual']

# Tarifas confirmadas: (medio, día desde, día hasta, monto). Medio vacío = general.
TARIFAS = {
    'DJ_INICIAL': [('EFE', 1, 10, 90000), ('TRA', 1, 15, 100000), ('', 16, 20, 110000)],
    'DJ_INICIAL_IND': [('EFE', 1, 10, 120000), ('TRA', 1, 15, 130000), ('', 16, 20, 140000)],
    'DJ_AVANZADO': [('EFE', 1, 10, 100000), ('TRA', 1, 15, 110000), ('', 16, 20, 120000)],
    'DJ_AVANZADO_IND': [('EFE', 1, 10, 130000), ('TRA', 1, 15, 140000), ('', 16, 20, 150000)],
    'DJ_PROFESIONAL': [('EFE', 1, 10, 100000), ('TRA', 1, 15, 110000), ('', 16, 20, 120000)],
    'DJ_PROFESIONAL_IND': [('EFE', 1, 10, 130000), ('TRA', 1, 15, 140000), ('', 16, 20, 150000)],
    'PRODUCCION': [('', 1, 10, 100000), ('', 11, 20, 110000)],
    'CANTO': [('EFE', 1, 10, 95000), ('TRA', 1, 15, 110000), ('', 16, 20, 120000)],
    'GUITARRA_BAJO': [('', 1, 10, 85000), ('', 11, 20, 95000)],
    'PIANO': [('', 1, 10, 90000), ('', 11, 20, 100000)],
}

# (disciplina, nombre, nivel, estilo, duración, individual, cupo por comisión, tarifa,
#  periodos, edad_minima, edad_maxima, dia_hora)
CURSOS = [
    ('DJ', 'DJ inicial con controlador · Música urbana', 'Inicial', 'Urbana', 'Trimestral · 2 hs por clase', False, 5, 'DJ_INICIAL', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ inicial con controlador · Música electrónica', 'Inicial', 'Electrónica', 'Trimestral · 2 hs por clase', False, 5, 'DJ_INICIAL', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ inicial con controlador (individual)', 'Inicial', '', '3 meses · 1 clase semanal de 1 hora', True, 1, 'DJ_INICIAL_IND', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ avanzado con CDJs · Música urbana', 'Avanzado', 'Urbana', 'Trimestral · 2 hs por clase', False, 4, 'DJ_AVANZADO', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ avanzado con CDJs · Música electrónica', 'Avanzado', 'Electrónica', 'Trimestral · 2 hs por clase', False, 5, 'DJ_AVANZADO', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ avanzado con CDJs (individual)', 'Avanzado', '', '3 meses · 1 clase semanal de 1 hora', True, 1, 'DJ_AVANZADO_IND', TRI, 14, None, 'A confirmar'),
    ('DJ', 'DJ profesional con vinilos', 'Profesional', '', 'Trimestral · 2 hs por clase', False, 3, 'DJ_PROFESIONAL', TRI, 16, None, 'A confirmar'),
    ('DJ', 'DJ profesional con vinilos (individual)', 'Profesional', '', '3 meses · 1 clase semanal de 1 hora', True, 1, 'DJ_PROFESIONAL_IND', TRI, 16, None, 'A confirmar'),

    ('Producción musical', 'Producción con Ableton Live · Música electrónica', '', 'Electrónica', 'Trimestral · 2 hs por clase', False, 8, 'PRODUCCION', TRI, 14, None, 'A confirmar'),
    ('Producción musical', 'Producción con FL Studio · Música urbana', '', 'Urbana', 'Trimestral · 2 hs por clase', False, 8, 'PRODUCCION', TRI, 14, None, 'A confirmar'),

    ('Canto', 'Canto inicial', 'Inicial', '', 'Anual · 2 hs por clase', False, 6, 'CANTO', ANU, 15, None, 'A confirmar'),
    ('Canto', 'Canto intermedio', 'Intermedio', '', 'Anual · 2 hs por clase', False, 6, 'CANTO', ANU, 15, None, 'A confirmar'),
    ('Canto', 'Canto avanzado', 'Avanzado', '', 'Anual · 2 hs por clase', False, 6, 'CANTO', ANU, 15, None, 'A confirmar'),
    ('Canto', 'Canto Kids', 'Kids', '', 'Anual · 2 hs por clase', False, 6, 'CANTO', ANU, 11, 14, 'Martes · 16:00 a 18:00'),

    ('Guitarra', 'Guitarra', '', '', 'Anual · individual', True, 1, 'GUITARRA_BAJO', ANU, 12, None, 'A confirmar'),
    ('Bajo', 'Bajo', '', '', 'Anual · individual', True, 1, 'GUITARRA_BAJO', ANU, 12, None, 'A confirmar'),
    ('Piano', 'Piano', '', '', 'Anual · individual', True, 1, 'PIANO', ANU, 12, None, 'A confirmar'),
]

IMAGENES = {'DJ': 'img/fotos/eureka-dj-mezcla.jpg'}


class Command(BaseCommand):
    help = 'Carga el catálogo confirmado 2027. Se puede ejecutar varias veces sin duplicar datos.'

    @transaction.atomic
    def handle(self, *args, **options):
        periodos = {}
        for clave, datos in PERIODOS.items():
            periodos[clave], _ = Periodo.objects.update_or_create(nombre=datos['nombre'], defaults=datos)

        disciplinas = {}
        for nombre in sorted({fila[0] for fila in CURSOS}):
            disciplinas[nombre], _ = Disciplina.objects.get_or_create(nombre=nombre)

        for disc, nombre, nivel, estilo, duracion, individual, cupo, tarifa, claves, edad_minima, edad_maxima, dia_hora in CURSOS:
            curso, _ = Curso.objects.update_or_create(
                disciplina=disciplinas[disc],
                nombre=nombre,
                defaults={
                    'nivel': nivel,
                    'estilo': estilo,
                    'duracion': duracion,
                    'individual': individual,
                    'edad_minima': edad_minima,
                    'edad_maxima': edad_maxima,
                },
            )
            for clave in claves:
                Comision.objects.update_or_create(
                    curso=curso,
                    periodo=periodos[clave],
                    dia_hora=dia_hora,
                    defaults={'cupo': cupo},
                )
            for medio, desde, hasta, monto in TARIFAS[tarifa]:
                Tarifa.objects.update_or_create(
                    curso=curso, anio=ANIO, dia_desde=desde, dia_hasta=hasta, medio=medio,
                    defaults={'monto': monto},
                )

        Matricula.objects.update_or_create(anio=ANIO, defaults={'monto': 22500})

        self.stdout.write(self.style.SUCCESS(
            f'Catálogo cargado: {Curso.objects.count()} cursos, {Comision.objects.count()} comisiones.'
        ))