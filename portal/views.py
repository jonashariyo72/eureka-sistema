import unicodedata

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from cursos.inscripcion import lugares_ocupados, tiene_matricula_exenta
from cursos.mercadopago import obtener_tarifa_cuota
from cursos.models import Curso, Inscripcion, Matricula, Pago

from .utils import estado_cupos


ORDEN_DJING = [
    'dj inicial con controlador · orientacion urbana',
    'dj inicial con controlador · musica urbana',
    'dj inicial con controlador · orientacion electronica',
    'dj inicial con controlador · musica electronica',
    'dj avanzado con cdjs · orientacion urbana',
    'dj avanzado con cdjs · musica urbana',
    'dj avanzado con cdjs · orientacion electronica',
    'dj avanzado con cdjs · musica electronica',
    'dj profesional con vinilos',
    'dj inicial con controlador (individual)',
    'dj avanzado con cdjs (individual)',
    'dj profesional con vinilos (individual)',
]

ORDEN_CANTO = [
    "canto teen's",
    'canto teens',
    'canto kids',
    'canto inicial',
    'canto intermedio',
    'canto avanzado',
]


def _normalizar_titulo(texto):
    texto = (texto or '').lower().strip()
    texto = texto.replace('´', "'").replace('’', "'").replace('·', '·')
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(ch for ch in texto if not unicodedata.combining(ch))
    return ' '.join(texto.split())


def _clave_orden(nombre, lista_orden):
    norm = _normalizar_titulo(nombre)
    for idx, patron in enumerate(lista_orden):
        if norm == _normalizar_titulo(patron):
            return (0, idx, norm)
    return (1, len(lista_orden), norm)


def home(request):
    return render(request, 'portal/home.html')


def cursos(request):
    hoy = timezone.localdate()
    grupos_orden = [
        ('djing', 'DJing', 'Controladores, CDJs, vinilos y mezcla en vivo.'),
        ('canto', 'Canto', 'Técnica vocal, interpretación y entrenamiento para todas las edades.'),
        ('instrumentos', 'Instrumentos', 'Clases individuales de bajo, guitarra y piano.'),
        ('produccion', 'Producción musical', 'Composición, mezcla y producción en estudio.'),
    ]
    agrupados = {
        clave: {'clave': clave, 'titulo': titulo, 'descripcion': desc, 'cursos': [], 'abiertos': 0}
        for clave, titulo, desc in grupos_orden
    }

    queryset = (Curso.objects.filter(activo=True)
                .select_related('disciplina')
                .prefetch_related('comisiones__periodo')
                .order_by('nombre'))

    for curso in queryset:
        vigentes = [c for c in curso.comisiones.all() if c.periodo.inscripcion_hasta >= hoy]
        if vigentes:
            periodo = min((c.periodo for c in vigentes), key=lambda p: p.inscripcion_hasta)
            lugares = sum(
                max(c.cupo - lugares_ocupados(c), 0)
                for c in vigentes if c.periodo_id == periodo.id
            )
            if periodo.inscripcion_desde > hoy:
                estado = 'proximamente'
            elif lugares == 0:
                estado = 'completo'
            else:
                estado = estado_cupos(lugares)
        else:
            lugares = 0
            estado = 'proximamente'

        disc = (curso.disciplina.nombre or '').lower()
        nom = (curso.nombre or '').lower()
        if 'dj' in disc or 'dj' in nom:
            clave = 'djing'
        elif 'canto' in disc or 'canto' in nom:
            clave = 'canto'
        elif 'producc' in disc or 'producc' in nom or 'fl studio' in nom:
            clave = 'produccion'
        else:
            clave = 'instrumentos'

        agrupados[clave]['cursos'].append({
            'pk': curso.pk,
            'nombre': curso.nombre,
            'nivel': curso.nivel or curso.disciplina.nombre,
            'duracion': curso.duracion,
            'precio': curso.precio_desde(),
            'lugares': lugares,
            'categoria': curso.disciplina.nombre,
            'imagen': curso.imagen_url,
            'estado': estado,
        })
        if estado in ('disponible', 'pocos'):
            agrupados[clave]['abiertos'] += 1

    agrupados['djing']['cursos'].sort(key=lambda item: _clave_orden(item['nombre'], ORDEN_DJING))
    agrupados['canto']['cursos'].sort(key=lambda item: _clave_orden(item['nombre'], ORDEN_CANTO))

    categorias = [g for g in agrupados.values() if g['cursos']]
    return render(request, 'portal/cursos.html', {'categorias': categorias})


def turnos(request):
    return render(request, 'portal/turnos.html')


ESTADOS_VISUALES = {
    Inscripcion.Estado.CONFIRMADA: ('Confirmada', 'exito'),
    Inscripcion.Estado.CANCELADA: ('Dada de baja', 'agotado'),
}


def _item_inscripcion(ins):
    etiqueta, tono = ESTADOS_VISUALES.get(ins.estado, ('', 'neutro'))
    if ins.estado == Inscripcion.Estado.CONFIRMADA:
        pago = 'Pagada con Mercado Pago' if 'Pagado en MP' in (ins.notas or '') else 'Confirmada por administración'
    else:
        pago = '—'
    return {'obj': ins, 'etiqueta': etiqueta, 'tono': tono, 'pago': pago}


@login_required
def mi_cuenta(request):
    inscripciones = (Inscripcion.objects
                     .filter(alumno=request.user)
                     .select_related('comision__curso__disciplina', 'comision__periodo')
                     .order_by('-creada'))
    items = [_item_inscripcion(i) for i in inscripciones]

    activas = [i for i in items if i['obj'].estado == Inscripcion.Estado.CONFIRMADA]
    historial = [i for i in items if i['obj'].estado == Inscripcion.Estado.CANCELADA]
    matricula = Matricula.objects.order_by('-anio').first()
    es_exento = tiene_matricula_exenta(request.user)

    hoy = timezone.localdate()
    opciones_cuota = []
    for item in activas:
        ins = item['obj']
        tarifa_hoy, motivo = obtener_tarifa_cuota(ins.comision.curso, hoy.year, hoy.day)
        opciones_cuota.append({
            'inscripcion': ins,
            'monto': tarifa_hoy.monto if tarifa_hoy else None,
            'motivo': motivo,
        })

    meses_anio = [
        (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
        (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
        (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
    ]
    historial_pagos = (
        Pago.objects
        .filter(alumno=request.user)
        .select_related('inscripcion__comision__curso')
        .order_by('-fecha_pago', '-creado')
    )

    return render(request, 'portal/mi_cuenta.html', {
        'activas': activas,
        'historial': historial,
        'con_pagos': activas,
        'matricula': 0 if es_exento else (matricula.monto if matricula else 0),
        'es_alumno': bool(activas) or es_exento,
        'hay_actividad': bool(items) or es_exento,
        'es_exento': es_exento,
        'opciones_cuota': opciones_cuota,
        'meses_anio': meses_anio,
        'mes_actual': hoy.month,
        'anio_actual': hoy.year,
        'dia_actual': hoy.day,
        'historial_pagos': historial_pagos,
    })