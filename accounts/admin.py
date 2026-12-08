from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioAdminCreationForm
from .models import CanjeClaveMatricula, ClaveMatricula, Usuario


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

class CanjeInline(admin.TabularInline):
    model = CanjeClaveMatricula
    extra = 0
    readonly_fields = ('alumno', 'canjeada_en')
    can_delete = True


@admin.register(ClaveMatricula)
class ClaveMatriculaAdmin(admin.ModelAdmin):
    list_display = ('curso', 'codigo', 'activa', 'cantidad_canjes', 'creada')
    list_filter = ('activa', 'curso')
    search_fields = ('codigo', 'curso__nombre')
    readonly_fields = ('creada',)
    inlines = [CanjeInline]

    @admin.display(description='Alumnos que la usaron')
    def cantidad_canjes(self, obj):
        return obj.canjes.count()


@admin.register(CanjeClaveMatricula)
class CanjeClaveMatriculaAdmin(admin.ModelAdmin):
    list_display = ('alumno', 'clave', 'canjeada_en')
    list_filter = ('clave__curso',)
    search_fields = ('alumno__email', 'alumno__first_name', 'alumno__last_name', 'clave__codigo')
    readonly_fields = ('canjeada_en',)