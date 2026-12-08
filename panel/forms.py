from django import forms
from django.utils import timezone

from cursos.models import Comision, Curso, Disciplina, Matricula, Periodo, SesionClase, Tarifa


CLASE_INPUT = 'w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 focus:border-eureka outline-none'

INPUT_CLASS = (
    'w-full rounded-xl border border-white/10 bg-eureka-negro px-4 py-2.5 '
    'text-sm text-white placeholder-white/40 focus:border-eureka focus:outline-none'
)
CHECKBOX_CLASS = 'h-4 w-4 rounded border-white/20 bg-eureka-negro text-eureka focus:ring-eureka'


class SesionForm(forms.ModelForm):
    class Meta:
        model = SesionClase
        fields = ['comision', 'fecha', 'hora_inicio', 'hora_fin']
        widgets = {
            'comision': forms.Select(attrs={'class': CLASE_INPUT}),
            'fecha': forms.DateInput(attrs={'class': CLASE_INPUT, 'type': 'date'}),
            'hora_inicio': forms.TimeInput(attrs={'class': CLASE_INPUT, 'type': 'time'}),
            'hora_fin': forms.TimeInput(attrs={'class': CLASE_INPUT, 'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comision'].queryset = (
            Comision.objects
            .filter(periodo__fin_cursada__gte=timezone.localdate())
            .select_related('curso', 'periodo')
            .order_by('curso__nombre')
        )
        self.fields['comision'].label_from_instance = (
            lambda c: f'{c.curso.nombre} · {c.periodo.nombre} · {c.dia_hora}'
        )
        for campo in self.fields.values():
            campo.widget.attrs.setdefault('class', CLASE_INPUT)

    def clean(self):
        datos = super().clean()
        inicio = datos.get('hora_inicio')
        fin = datos.get('hora_fin')
        if inicio and fin and fin <= inicio:
            self.add_error('hora_fin', 'La hora de fin debe ser posterior a la de inicio.')
        return datos


class DisciplinaForm(forms.ModelForm):
    class Meta:
        model = Disciplina
        fields = ['nombre']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: Producción Musical, DJ, Canto...'}),
        }


class PeriodoForm(forms.ModelForm):
    class Meta:
        model = Periodo
        fields = ['nombre', 'tipo', 'inicio_cursada', 'fin_cursada', 'inscripcion_desde', 'inscripcion_hasta']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: 1er Trimestre 2027'}),
            'tipo': forms.Select(attrs={'class': INPUT_CLASS}),
            'inicio_cursada': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'fin_cursada': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'inscripcion_desde': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'inscripcion_hasta': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
        }


class CursoForm(forms.ModelForm):
    class Meta:
        model = Curso
        fields = [
            'disciplina', 'nombre', 'nivel', 'estilo', 'duracion',
            'individual', 'activo', 'edad_minima', 'edad_maxima',
            'imagen', 'descripcion', 'que_aprenderas', 'plan_de_estudio',
        ]
        widgets = {
            'disciplina': forms.Select(attrs={'class': INPUT_CLASS}),
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: Producción Musical Inicial'}),
            'nivel': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: Inicial, Intermedio'}),
            'estilo': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: Electrónica, Urbano'}),
            'duracion': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: 3 meses · 1 clase semanal'}),
            'individual': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASS}),
            'activo': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASS}),
            'edad_minima': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Opcional'}),
            'edad_maxima': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Opcional'}),
            'imagen': forms.ClearableFileInput(
                attrs={
                    'accept': 'image/png,image/jpeg,image/jpg,image/webp',
                    'class': 'text-xs text-white/70 file:mr-3 file:rounded-lg file:border-0 file:bg-eureka file:px-3 file:py-1.5 file:text-xs file:font-bold file:text-eureka-negro',
                }
            ),
            'descripcion': forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 3}),
            'que_aprenderas': forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 4, 'placeholder': 'Un punto por línea'}),
            'plan_de_estudio': forms.ClearableFileInput(
                attrs={'class': 'text-xs text-white/70 file:mr-3 file:rounded-lg file:border-0 file:bg-eureka file:px-3 file:py-1.5 file:text-xs file:font-bold file:text-eureka-negro'}
            ),
        }


class ComisionForm(forms.ModelForm):
    class Meta:
        model = Comision
        fields = ['curso', 'periodo', 'dia_hora', 'cupo']
        widgets = {
            'curso': forms.Select(attrs={'class': INPUT_CLASS}),
            'periodo': forms.Select(attrs={'class': INPUT_CLASS}),
            'dia_hora': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej: Martes 18:00 a 20:00 hs'}),
            'cupo': forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': 1}),
        }


class TarifaForm(forms.ModelForm):
    class Meta:
        model = Tarifa
        fields = ['curso', 'anio', 'dia_desde', 'dia_hasta', 'medio', 'monto']
        widgets = {
            'curso': forms.Select(attrs={'class': INPUT_CLASS}),
            'anio': forms.NumberInput(attrs={'class': INPUT_CLASS}),
            'dia_desde': forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': 1, 'max': 31}),
            'dia_hasta': forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': 1, 'max': 31}),
            'medio': forms.Select(attrs={'class': INPUT_CLASS}),
            'monto': forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Vacío = A confirmar'}),
        }


class MatriculaForm(forms.ModelForm):
    class Meta:
        model = Matricula
        fields = ['anio', 'monto']
        widgets = {
            'anio': forms.NumberInput(attrs={'class': INPUT_CLASS}),
            'monto': forms.NumberInput(attrs={'class': INPUT_CLASS}),
        }