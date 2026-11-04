from django import forms
from django.utils import timezone

from cursos.models import Comision

CLASE_INPUT = 'w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 focus:border-eureka outline-none'


class SesionForm(forms.Form):
    comision = forms.ModelChoiceField(queryset=Comision.objects.none(), label='Comisión')
    fecha = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label='Fecha')
    hora_inicio = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), label='Hora de inicio')
    hora_fin = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), label='Hora de fin')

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
        inicio, fin = datos.get('hora_inicio'), datos.get('hora_fin')
        if inicio and fin and fin <= inicio:
            raise forms.ValidationError('La hora de fin tiene que ser posterior a la de inicio.')
        return datos