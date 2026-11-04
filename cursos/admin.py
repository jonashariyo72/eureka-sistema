from django.contrib import admin
from .models import Comision, Curso, Disciplina, Inscripcion, Matricula, Periodo, Tarifa
from django import forms
from django.contrib import admin, messages
from django.utils import timezone
from .inscripcion import inscribir, YaInscripto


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
        return obj.inscripciones.filter(
            estado__in=['RES', 'CON'],
        ).count()

    @admin.display(description='Libres')
    def libres(self, obj):
        return max(obj.cupo - self.ocupados(obj), 0)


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
    list_display = ('alumno', 'comision', 'estado', 'origen', 'forzada', 'vence_en', 'creada')
    list_filter = ('estado', 'origen', 'forzada', 'comision__periodo', 'comision__curso__disciplina')
    search_fields = ('alumno__email', 'alumno__first_name', 'alumno__last_name', 'alumno__dni', 'comision__curso__nombre')
    readonly_fields = ('estado', 'origen', 'forzada', 'vence_en', 'creada')
    list_select_related = ('alumno', 'comision__curso', 'comision__periodo')
    actions = ['confirmar_pago', 'cancelar_inscripcion']

    def save_model(self, request, obj, form, change):
        if change:
            # Edición de una inscripción existente: no se recalcula el cupo
            super().save_model(request, obj, form, change)
            return

        forzar = form.cleaned_data.get('forzar_cupo', False)
        try:
            creada = inscribir(
                alumno=obj.alumno,
                comision=obj.comision,
                origen=Inscripcion.Origen.ADMIN,
                forzar=forzar,
                notas=obj.notas,
            )
        except YaInscripto as error:
            self.message_user(request, str(error), level=messages.ERROR)
            return

        # Reemplaza el objeto que todavía no se guardó por el que creó la lógica
        obj.pk = creada.pk

        if creada.estado == Inscripcion.Estado.ESPERA:
            self.message_user(
                request,
                f'La comisión está llena: {obj.alumno} quedó en lista de espera.',
                level=messages.WARNING,
            )
        elif creada.forzada:
            self.message_user(
                request,
                f'Cupo forzado: {obj.alumno} quedó reservado superando el cupo de la comisión.',
                level=messages.WARNING,
            )
        else:
            self.message_user(
                request,
                f'{obj.alumno} quedó reservado. Vence el {timezone.localtime(creada.vence_en):%d/%m %H:%M}.',
                level=messages.SUCCESS,
            )

    @admin.action(description='Confirmar pago (matrícula o cuota recibida)')
    def confirmar_pago(self, request, queryset):
        actualizadas = queryset.filter(estado=Inscripcion.Estado.RESERVADA).update(
            estado=Inscripcion.Estado.CONFIRMADA, vence_en=None,
        )
        self.message_user(request, f'{actualizadas} inscripción(es) confirmada(s).', level=messages.SUCCESS)

    @admin.action(description='Cancelar inscripción')
    def cancelar_inscripcion(self, request, queryset):
        actualizadas = queryset.exclude(
            estado__in=[Inscripcion.Estado.CANCELADA, Inscripcion.Estado.VENCIDA],
        ).update(estado=Inscripcion.Estado.CANCELADA)
        self.message_user(request, f'{actualizadas} inscripción(es) cancelada(s).', level=messages.SUCCESS)