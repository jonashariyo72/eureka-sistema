from django.core.management.base import BaseCommand

from cursos.inscripcion import liberar_vencidas


class Command(BaseCommand):
    help = 'Vence las reservas sin pagar y promueve la lista de espera.'

    def handle(self, *args, **options):
        vencidas, promovidas = liberar_vencidas()
        self.stdout.write(self.style.SUCCESS(
            f'Reservas vencidas: {vencidas} · Promovidas desde espera: {promovidas}'
        ))