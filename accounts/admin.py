from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioAdminCreationForm
from .models import ClaveMatricula, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    add_form = UsuarioAdminCreationForm
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'dni', 'rol', 'is_staff')
    list_filter = ('rol', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name', 'dni')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Datos personales', {'fields': ('first_name', 'last_name', 'dni', 'telefono')}),
        ('Rol y permisos', {'fields': ('rol', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {'fields': ('email', 'first_name', 'last_name', 'dni', 'telefono', 'rol', 'password1', 'password2')}),
    )

@admin.register(ClaveMatricula)
class ClaveMatriculaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'usada_por', 'creada')
    list_filter = ('usada_por',)
    search_fields = ('codigo', 'usada_por__email')
    readonly_fields = ('usada_por', 'creada')