from django.core.management.base import BaseCommand
from django.db import transaction

from cursos.models import Comision, Curso, Periodo

# Cupo por tipo de bloque
GRUPAL, INDIVIDUAL = 'grupal', 'individual'

# (nombre exacto del curso, cupo, [horarios])
HORARIOS = {
    'DJ inicial con controlador · Música electrónica': (5, [
        'Lunes 16 a 18 hs', 'Jueves 10 a 12 hs', 'Jueves 14 a 16 hs',
        'Jueves 18 a 20 hs', 'Viernes 16 a 18 hs',
    ]),
    'DJ inicial con controlador · Música urbana': (5, [
        'Lunes 14 a 16 hs', 'Lunes 18 a 20 hs', 'Jueves 16 a 18 hs',
        'Viernes 10 a 12 hs', 'Viernes 14 a 16 hs',
    ]),
    'DJ avanzado con CDJs · Música electrónica': (4, [
        'Martes 10 a 12 hs', 'Martes 14 a 16 hs', 'Martes 16 a 18 hs',
        'Miércoles 18 a 20 hs',
    ]),
    'DJ avanzado con CDJs · Música urbana': (4, [
        'Martes 18 a 20 hs', 'Miércoles 10 a 12 hs', 'Miércoles 14 a 16 hs',
        'Miércoles 16 a 18 hs',
    ]),
    'DJ profesional con vinilos': (3, [
        'Lunes 12 a 13:30 hs', 'Miércoles 14 a 15:30 hs',
        'Miércoles 16 a 17:30 hs', 'Jueves 20 a 21:30 hs',
    ]),
    # Individuales: cupo 1
    'DJ inicial con controlador (individual)': (1, [
        'Lunes 10 a 11 hs', 'Lunes 11 a 12 hs', 'Lunes 13 a 14 hs',
        'Jueves 12 a 13 hs', 'Jueves 13 a 14 hs',
        'Viernes 12 a 13 hs', 'Viernes 13 a 14 hs',
    ]),
    'DJ avanzado con CDJs (individual)': (1, [
        'Martes 12 a 13 hs', 'Martes 13 a 14 hs',
        'Miércoles 12 a 13 hs', 'Miércoles 13 a 14 hs',
    ]),
    'DJ profesional con vinilos (individual)': (1, [
        'Lunes 10 a 11 hs', 'Miércoles 10 a 11 hs',
        'Miércoles 12 a 13 hs', 'Viernes 11 a 12 hs',
    ]),
}

TRIMESTRES = ['1er trimestre 2027', '2do trimestre 2027', '3er trimestre 2027']


class Command(BaseCommand):
    help = 'Carga las comisiones (horarios y cupos) de los cursos DJ en los trimestres 2027.'

    @transaction.atomic
    def handle(self, *args, **options):
        creadas = 0
        for nombre_curso, (cupo, horarios) in HORARIOS.items():
            curso = Curso.objects.filter(nombre=nombre_curso).first()
            if curso is None:
                self.stdout.write(self.style.WARNING(f'No existe el curso: {nombre_curso}'))
                continue

            for nombre_periodo in TRIMESTRES:
                periodo = Periodo.objects.filter(nombre=nombre_periodo).first()
                if periodo is None:
                    self.stdout.write(self.style.WARNING(f'No existe el periodo: {nombre_periodo}'))
                    continue

                for horario in horarios:
                    _, nueva = Comision.objects.get_or_create(
                        curso=curso,
                        periodo=periodo,
                        dia_hora=horario,
                        defaults={'cupo': cupo},
                    )
                    if nueva:
                        creadas += 1

        self.stdout.write(self.style.SUCCESS(f'Comisiones creadas: {creadas}'))