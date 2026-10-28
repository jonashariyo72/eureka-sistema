def estado_cupos(lugares):
    if lugares <= 0:
        return 'completo'
    if lugares <= 3:
        return 'ultimos'
    return 'disponible'