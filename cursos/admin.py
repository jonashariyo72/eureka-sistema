from django.contrib import admin

from .models import Comision, Curso, Disciplina, Matricula, Periodo, Tarifa


class ComisionInline(admin.TabularInline):
    model = Comision
    extra = 0


class TarifaInline(admin.TabularInline):
    model = Tarifa
    extra = 0
    fields = ('anio', 'dia_desde', 'dia_hasta', 'medio', 'monto')


@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'disciplina', 'nivel', 'duracion', 'activo')
    list_filter = ('disciplina', 'activo')
    search_fields = ('nombre',)
    inlines = [ComisionInline, TarifaInline]


@admin.register(Periodo)
class PeriodoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo', 'inicio_cursada', 'fin_cursada', 'inscripcion_desde', 'inscripcion_hasta')


@admin.register(Disciplina)
class DisciplinaAdmin(admin.ModelAdmin):
    search_fields = ('nombre',)


@admin.register(Comision)
class ComisionAdmin(admin.ModelAdmin):
    list_display = ('curso', 'periodo', 'dia_hora', 'cupo')
    list_filter = ('periodo',)


@admin.register(Matricula)
class MatriculaAdmin(admin.ModelAdmin):
    list_display = ('anio', 'monto')