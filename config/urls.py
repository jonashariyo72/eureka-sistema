from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts import views as accounts_views
from accounts.forms import LoginForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        authentication_form=LoginForm,
    ), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/registro/', accounts_views.registro, name='registro'),
    path('curso/', include('cursos.urls')),
    path('panel/', include('panel.urls')),
    path('', include('portal.urls')),
    path('mi-cuenta/clave-matricula/', accounts_views.canjear_clave, name='canjear_clave'),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)