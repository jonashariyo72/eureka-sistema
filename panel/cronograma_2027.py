DIAS_SEMANA = [
    ('LUN', 'Lunes'),
    ('MAR', 'Martes'),
    ('MIE', 'Miércoles'),
    ('JUE', 'Jueves'),
    ('VIE', 'Viernes'),
]

# Cada hora representa el inicio de una franja de 60 min (ej: 10:00 = 10:00 a 11:00, 19:00 = 19:00 a 20:00)
HORAS_GRILLA = list(range(10, 21))  # 10:00 a 20:00

# Formato de cada bloque: (hora_inicio, duracion_horas, titulo, subtitulo, estilo_css)
CRONOGRAMA_2027 = {
    'aula1': {
        'nombre': 'Aula 1',
        'subtitulo': 'DJ Inicial / Avanzado y Producción Musical',
        'horas': list(range(10, 20)),  # 10:00 a 19:00 (cierra 20:00)
        'dias': {
            'LUN': [
                (10, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (11, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (12, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (13, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (14, 2, 'DJ INICIAL', 'Urbano', 'bg-indigo-500/15 border-indigo-400/30 text-indigo-200'),
                (16, 2, 'DJ INICIAL', 'Electrónica', 'bg-lime-500/15 border-lime-400/30 text-lime-200'),
                (18, 2, 'DJ INICIAL', 'Urbano', 'bg-indigo-500/15 border-indigo-400/30 text-indigo-200'),
            ],
            'MAR': [
                (10, 2, 'DJ AVANZADO', 'Electrónica', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
                (12, 1, 'DJ AVANZADO', 'Individual', 'bg-zinc-500/20 border-zinc-400/30 text-zinc-200'),
                (13, 1, 'DJ AVANZADO', 'Individual', 'bg-zinc-500/20 border-zinc-400/30 text-zinc-200'),
                (14, 2, 'DJ AVANZADO', 'Electrónica', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
                (16, 2, 'DJ AVANZADO', 'Electrónica', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
                (18, 2, 'DJ AVANZADO', 'Urbano', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
            ],
            'MIE': [
                (10, 2, 'DJ AVANZADO', 'Urbano', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (12, 1, 'DJ AVANZADO', 'Individual', 'bg-zinc-500/20 border-zinc-400/30 text-zinc-200'),
                (13, 1, 'DJ AVANZADO', 'Individual', 'bg-zinc-500/20 border-zinc-400/30 text-zinc-200'),
                (14, 2, 'DJ AVANZADO', 'Urbano', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (16, 2, 'DJ AVANZADO', 'Urbano', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (18, 2, 'DJ AVANZADO', 'Electrónica', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
            ],
            'JUE': [
                (10, 2, 'DJ INICIAL', 'Electrónica', 'bg-lime-500/15 border-lime-400/30 text-lime-200'),
                (12, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (13, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (14, 2, 'DJ INICIAL', 'Electrónica', 'bg-lime-500/15 border-lime-400/30 text-lime-200'),
                (16, 2, 'DJ INICIAL', 'Urbano', 'bg-indigo-500/15 border-indigo-400/30 text-indigo-200'),
                (18, 2, 'DJ INICIAL', 'Electrónica', 'bg-lime-500/15 border-lime-400/30 text-lime-200'),
            ],
            'VIE': [
                (10, 2, 'DJ INICIAL', 'Urbano', 'bg-indigo-500/15 border-indigo-400/30 text-indigo-200'),
                (12, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (13, 1, 'DJ INICIAL', 'Individual', 'bg-cyan-500/15 border-cyan-400/30 text-cyan-200'),
                (14, 2, 'DJ INICIAL', 'Urbano', 'bg-indigo-500/15 border-indigo-400/30 text-indigo-200'),
                (16, 2, 'DJ INICIAL', 'Electrónica', 'bg-lime-500/15 border-lime-400/30 text-lime-200'),
                (18, 2, 'PRODUCCIÓN M.', 'Electrónica', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
            ],
        },
    },
    'aula2': {
        'nombre': 'Aula 2',
        'subtitulo': 'Canto, DJ Profesional y Prácticas de Vinilos / Canto',
        'horas': list(range(10, 21)),  # 10:00 a 20:00 (cierra 21:00)
        'dias': {
            'LUN': [
                (10, 1, 'DJ PROFESIONAL', 'Individual', 'bg-pink-500/20 border-pink-400/35 text-pink-200'),
                (11, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (12, 2, 'DJ PROFESIONAL', 'Electrónica', 'bg-pink-500/15 border-pink-400/30 text-pink-200'),
                (14, 2, 'CANTO Inicial', 'Prof. Rena', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
                (16, 2, 'CANTO Intermedio', 'Prof. Lau', 'bg-violet-500/20 border-violet-400/35 text-violet-200'),
                (18, 2, 'CANTO Inicial', 'Prof. Rena', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
            ],
            'MAR': [
                (10, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (11, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (12, 2, 'CANTO Inicial', 'Prof. Lau', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
                (14, 2, 'CANTO Intermedio', 'Prof. Lau', 'bg-violet-500/20 border-violet-400/35 text-violet-200'),
                (16, 2, 'CANTO Kids', 'Prof. Fabi', 'bg-lime-500/20 border-lime-400/35 text-lime-200'),
                (18, 2, 'CANTO Avanzado', 'Prof. Fabi', 'bg-emerald-500/20 border-emerald-400/35 text-emerald-200'),
            ],
            'MIE': [
                (10, 1, 'DJ PROFESIONAL', 'Individual', 'bg-pink-500/20 border-pink-400/35 text-pink-200'),
                (11, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (12, 1, 'DJ PROFESIONAL', 'Individual', 'bg-pink-500/20 border-pink-400/35 text-pink-200'),
                (13, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (14, 2, 'DJ PROFESIONAL', 'Electrónica', 'bg-pink-500/15 border-pink-400/30 text-pink-200'),
                (16, 2, 'DJ PROFESIONAL', 'Electrónica', 'bg-pink-500/15 border-pink-400/30 text-pink-200'),
                (18, 2, 'CANTO Intermedio', 'Prof. Lau', 'bg-violet-500/20 border-violet-400/35 text-violet-200'),
            ],
            'JUE': [
                (10, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (11, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (12, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (13, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (14, 2, 'CANTO Inicial', 'Prof. Lau', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
                (16, 2, 'CANTO Intermedio', 'Prof. Fabi', 'bg-violet-500/20 border-violet-400/35 text-violet-200'),
                (18, 2, 'CANTO Avanzado', 'Prof. Fabi', 'bg-emerald-500/20 border-emerald-400/35 text-emerald-200'),
                (20, 1, 'DJ PROFESIONAL', 'Electrónica', 'bg-pink-500/15 border-pink-400/30 text-pink-200'),
            ],
            'VIE': [
                (10, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (11, 1, 'DJ PROFESIONAL', 'Individual', 'bg-pink-500/20 border-pink-400/35 text-pink-200'),
                (12, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (13, 1, 'PRÁCTICAS', 'Canto', 'bg-yellow-500/20 border-yellow-400/35 text-yellow-200'),
                (14, 2, 'CANTO Inicial', 'Prof. Rena', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
                (16, 2, 'CANTO Inicial', 'Prof. Rena', 'bg-amber-400/20 border-amber-300/35 text-amber-200'),
                (18, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
                (19, 1, 'PRÁCTICAS', 'Vinilos', 'bg-fuchsia-500/15 border-fuchsia-400/30 text-fuchsia-200'),
            ],
        },
    },
    'eurekaroom1': {
        'nombre': 'EurekaRoom I',
        'subtitulo': 'Prácticas & REC (CDJs / RX3) y DJ Intermedio',
        'horas': list(range(10, 20)),  # 10:00 a 19:00
        'dias': {
            'LUN': [
                (10, 10, 'PRÁCTICAS & REC', 'CDJs', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
            ],
            'MAR': [
                (10, 2, 'DJ INTERMEDIO', 'Urbano', 'bg-eureka/15 border-eureka/35 text-eureka'),
                (12, 2, 'PRÁCTICAS & REC', 'CDJs', 'bg-purple-500/20 border-purple-400/35 text-purple-200'),
                (14, 6, 'PRÁCTICAS & REC', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
            ],
            'MIE': [
                (10, 10, 'PRÁCTICAS & REC', 'CDJs', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
            ],
            'JUE': [
                (10, 8, 'PRÁCTICAS & REC', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
                (18, 2, 'DJ INTERMEDIO', 'Urbano', 'bg-eureka/15 border-eureka/35 text-eureka'),
            ],
            'VIE': [
                (10, 8, 'PRÁCTICAS & REC', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
                (18, 2, 'DJ INTERMEDIO', 'Urbano', 'bg-eureka/15 border-eureka/35 text-eureka'),
            ],
        },
    },
    'eurekaroom2': {
        'nombre': 'EurekaRoom II',
        'subtitulo': 'Guitarra Individual, Piano Individual y Prácticas RX3',
        'horas': list(range(10, 20)),  # 10:00 a 19:00
        'dias': {
            'LUN': [
                (10, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (11, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (12, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (13, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (14, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (15, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (16, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (17, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (18, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (19, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
            ],
            'MAR': [
                (10, 5, 'PRÁCTICAS', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
                (15, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (16, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (17, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (18, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (19, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
            ],
            'MIE': [
                (10, 10, 'PRÁCTICAS', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
            ],
            'JUE': [
                (10, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (11, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (12, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (13, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (14, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (15, 1, 'GUITARRA', 'Individual', 'bg-rose-500/20 border-rose-400/35 text-rose-200'),
                (16, 4, 'PRÁCTICAS', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
            ],
            'VIE': [
                (10, 5, 'PRÁCTICAS', 'RX3', 'bg-orange-500/20 border-orange-400/35 text-orange-200'),
                (15, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (16, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (17, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (18, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
                (19, 1, 'PIANO', 'Individual', 'bg-sky-500/20 border-sky-400/35 text-sky-200'),
            ],
        },
    },
}


def construir_grillas_salas():
    """Precalcula filas con rowspan exacto para que el template dibuje la grilla sin lógica pesada."""
    salas_render = []
    for sala_id, info in CRONOGRAMA_2027.items():
        horas = info['horas']
        inicios = {}
        cubiertas = set()

        for dia_cod, _ in DIAS_SEMANA:
            for hora_ini, duracion, titulo, subtitulo, css in info['dias'].get(dia_cod, []):
                inicios[(hora_ini, dia_cod)] = {
                    'rowspan': duracion,
                    'titulo': titulo,
                    'subtitulo': subtitulo,
                    'css': css,
                    'rango': f'{hora_ini:02d}:00 - {hora_ini + duracion:02d}:00',
                }
                for h in range(hora_ini + 1, hora_ini + duracion):
                    cubiertas.add((h, dia_cod))

        filas = []
        for h in horas:
            celdas = []
            for dia_cod, _ in DIAS_SEMANA:
                if (h, dia_cod) in cubiertas:
                    continue
                bloque = inicios.get((h, dia_cod))
                celdas.append({'tipo': 'bloque', **bloque} if bloque else {'tipo': 'vacia'})
            filas.append({'hora': f'{h:02d}:00', 'celdas': celdas})

        salas_render.append({
            'id': sala_id,
            'nombre': info['nombre'],
            'subtitulo': info['subtitulo'],
            'filas': filas,
        })
    return salas_render