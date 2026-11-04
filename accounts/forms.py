import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from .models import Usuario

CLASE_INPUT = 'w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 focus:border-eureka outline-none'


class _EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email', widget=forms.EmailInput(attrs={'autofocus': True}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'autocomplete': 'off',
            'placeholder': 'tu@email.com',
            'class': CLASE_INPUT,
        })
        self.fields['password'].widget.attrs.update({
            'autocomplete': 'new-password',
            'placeholder': '••••••••',
            'class': CLASE_INPUT,
        })


class LoginForm(_EmailLoginForm):
    """Ingreso de alumnos. Los administradores tienen su propio acceso."""

    def clean(self):
        cleaned = super().clean()
        if self.user_cache is not None and self.user_cache.rol == 'ADMIN':
            raise forms.ValidationError('Los administradores ingresan por el acceso del panel.')
        return cleaned


class AdminLoginForm(_EmailLoginForm):
    """Ingreso del equipo: solo acepta cuentas con rol de administrador."""

    def clean(self):
        cleaned = super().clean()
        if self.user_cache is not None and self.user_cache.rol != 'ADMIN':
            raise forms.ValidationError('Esta cuenta no tiene acceso al panel. Ingresá desde el acceso de alumnos.')
        return cleaned


class FormularioConClave(forms.ModelForm):
    password1 = forms.CharField(label='Contraseña', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Repetir contraseña', widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            campo.widget.attrs.setdefault('class', CLASE_INPUT)
            if nombre in ('password1', 'password2'):
                # Le dice al navegador que es una clave nueva: no la completa con una guardada
                campo.widget.attrs['autocomplete'] = 'new-password'
            else:
                campo.widget.attrs.setdefault('autocomplete', 'off')

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Las contraseñas no coinciden.')
        if p1:
            validate_password(p1, self.instance)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class RegistroAlumnoForm(FormularioConClave):
    class Meta:
        model = Usuario
        fields = ['first_name', 'last_name', 'dni', 'email', 'telefono']
        labels = {
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'dni': 'DNI',
            'email': 'Email',
            'telefono': 'Teléfono',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre in ['first_name', 'last_name', 'dni', 'email', 'telefono']:
            self.fields[nombre].required = True

    def clean_dni(self):
        dni = re.sub(r'\D', '', self.cleaned_data['dni'])
        if not 7 <= len(dni) <= 8:
            raise forms.ValidationError('Ingresá un DNI válido (7 u 8 números).')
        return dni

    def save(self, commit=True):
        user = super().save(commit=False)
        user.rol = Usuario.Rol.ALUMNO
        if commit:
            user.save()
        return user


class UsuarioAdminCreationForm(FormularioConClave):
    class Meta:
        model = Usuario
        fields = ['email', 'first_name', 'last_name', 'dni', 'telefono', 'rol']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = user.rol == Usuario.Rol.ADMIN
        if commit:
            user.save()
        return user