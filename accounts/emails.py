import logging
from email.mime.image import MIMEImage

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def enviar_bienvenida(usuario):
    site_url = settings.SITE_URL.rstrip('/')
    contexto = {
        'nombre': usuario.first_name or 'alumno',
        'site_url': site_url,
    }

    asunto = '¡Bienvenido a Eureka Academy!'
    texto = (
        f"Hola, {contexto['nombre']}!\n\n"
        "Tu cuenta en Eureka Academy ya está lista. Desde ahora podés anotarte a tus cursos "
        "y reservar turnos desde el celular.\n\n"
        f"Entrá a la web: {site_url}\n\n"
        "Eureka Academy · 3 e/ 58 y 59 #1266, La Plata"
    )
    html = render_to_string('emails/bienvenida.html', contexto)

    try:
        mensaje = EmailMultiAlternatives(asunto, texto, settings.DEFAULT_FROM_EMAIL, [usuario.email])
        mensaje.attach_alternative(html, 'text/html')
        mensaje.mixed_subtype = 'related'  # necesario para incrustar la imagen

        # El logo viaja dentro del mail, así no depende de que la web esté publicada.
        ruta_logo = settings.BASE_DIR / 'static' / 'img' / 'eureka-logo.png'
        with open(ruta_logo, 'rb') as archivo:
            logo = MIMEImage(archivo.read(), _subtype='png')
        logo.add_header('Content-ID', '<logo_eureka>')
        logo.add_header('Content-Disposition', 'inline', filename='eureka-logo.png')
        mensaje.attach(logo)

        mensaje.send()
    except Exception:
        # Si falla el envío, el registro igual se completa. El error queda en la consola.
        logger.exception('No se pudo enviar el mail de bienvenida a %s', usuario.email)