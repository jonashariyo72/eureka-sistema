from django import forms
from django.contrib import admin, messages

from .inscripcion import YaInscripto, cargar_inscripcion_admin, lugares_ocupados
from .models import Comision, Curso, Disciplina, Inscripcion, Matricula, Periodo, Tarifa, Pago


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
    list_display = ('curso', 'periodo', 'dia_hora', 'cupo', 'ocupados', 'libres')
    list_filter = ('periodo',)
    search_fields = ('curso__nombre',)

    @admin.display(description='Ocupados')
    def ocupados(self, obj):
        return lugares_ocupados(obj)

    @admin.display(description='Libres')
    def libres(self, obj):
        return max(obj.cupo - lugares_ocupados(obj), 0)


@admin.register(Matricula)
class MatriculaAdmin(admin.ModelAdmin):
    list_display = ('anio', 'monto')


class InscripcionAdminForm(forms.ModelForm):
    """Formulario para cargar inscripciones a mano desde el panel."""
    forzar_cupo = forms.BooleanField(
        required=False,
        label='Forzar cupo',
        help_text='Solo para casos excepcionales: anota aunque la comisión esté llena.',
    )

    class Meta:
        model = Inscripcion
        fields = ['alumno', 'comision', 'notas']


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    form = InscripcionAdminForm
    list_display = ('alumno', 'comision', 'estado', 'origen', 'forzada', 'creada')
    list_filter = ('estado', 'origen', 'forzada', 'comision__periodo', 'comision__curso__disciplina')
    search_fields = ('alumno__email', 'alumno__first_name', 'alumno__last_name', 'alumno__dni', 'comision__curso__nombre')
    readonly_fields = ('estado', 'origen', 'forzada', 'creada')
    list_select_related = ('alumno', 'comision__curso', 'comision__periodo')
    actions = ['dar_de_baja']

    def save_model(self, request, obj, form, change):
        if change:
            super().save_model(request, obj, form, change)
            return

        try:
            creada = cargar_inscripcion_admin(
                alumno=obj.alumno,
                comision=obj.comision,
                forzar=form.cleaned_data.get('forzar_cupo', False),
                notas=obj.notas,
            )
        except YaInscripto as error:
            self.message_user(request, str(error), level=messages.ERROR)
            return

        obj.pk = creada.pk

        if creada.forzada:
            self.message_user(request, f'Cupo forzado: {obj.alumno} quedó confirmado superando el cupo.', level=messages.WARNING)
        else:
            self.message_user(request, f'{obj.alumno} quedó confirmado.', level=messages.SUCCESS)

    @admin.action(description='Dar de baja (libera el lugar, sin reembolso)')
    def dar_de_baja(self, request, queryset):
        actualizadas = queryset.exclude(estado=Inscripcion.Estado.CANCELADA).update(
            estado=Inscripcion.Estado.CANCELADA,
        )
        self.message_user(request, f'{actualizadas} inscripción(es) dada(s) de baja.', level=messages.SUCCESS)

@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = (
        'alumno',
        'concepto',
        'inscripcion',
        'anio',
        'mes',
        'monto',
        'medio',
        'fecha_pago',
    )
    list_filter = ('concepto', 'medio', 'anio', 'mes')
    search_fields = (
        'alumno__first_name',
        'alumno__last_name',
        'alumno__email',
        'alumno__dni',
        'referencia_mp',
    )
    list_select_related = ('alumno', 'inscripcion__comision__curso', 'registrado_por')
    readonly_fields = ('creado',)