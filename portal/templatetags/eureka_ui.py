from django import template

register = template.Library()

BOTON_BASE = (
    'inline-flex items-center justify-center gap-2 rounded-full font-bold transition duration-200 '
    'hover:-translate-y-0.5 active:translate-y-0 focus-visible:outline-none focus-visible:ring-2 '
    'focus-visible:ring-eureka focus-visible:ring-offset-2 focus-visible:ring-offset-eureka-negro'
)

BOTON_VARIANTES = {
    'primario': 'bg-eureka text-eureka-negro shadow-glow hover:bg-eureka-hover',
    'secundario': 'border border-white/25 text-white hover:border-eureka hover:text-eureka',
    'fantasma': 'text-white/70 hover:text-eureka',
}

BOTON_TAMANOS = {
    'sm': 'px-4 py-2 text-sm',
    'md': 'px-6 py-3 text-sm',
    'lg': 'px-8 py-4 text-base',
}

BADGE_TONOS = {
    'exito': 'border-eureka/40 bg-eureka/15 text-eureka',
    'alerta': 'border-amber-400/40 bg-amber-400/15 text-amber-300',
    'agotado': 'border-white/20 bg-white/5 text-white/60',
    'neutro': 'border-white/15 bg-black/40 text-white/80 backdrop-blur',
}


@register.simple_tag
def boton_clases(variante='primario', tamano='md', ancho='auto'):
    partes = [
        BOTON_BASE,
        BOTON_VARIANTES.get(variante or 'primario', BOTON_VARIANTES['primario']),
        BOTON_TAMANOS.get(tamano or 'md', BOTON_TAMANOS['md']),
    ]
    if ancho == 'full':
        partes.append('w-full')
    return ' '.join(partes)


@register.simple_tag
def badge_clases(tono='neutro'):
    base = 'inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold uppercase tracking-widest'
    return f"{base} {BADGE_TONOS.get(tono or 'neutro', BADGE_TONOS['neutro'])}"

@register.filter
def pesos(valor):
    if valor is None:
        return 'A confirmar'
    return f"${valor:,}".replace(',', '.')