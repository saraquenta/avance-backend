from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/auth/',          include('usuarios.urls')),
    path('api/usuarios/',      include('usuarios.urls')),   
    path('api/personal/',      include('personal.urls')),
    path('api/evaluaciones/',  include('evaluaciones.urls')),
    path('api/disciplinas/',   include('disciplinas.urls')),
    path('api/meritos/',       include('meritos.urls')),
    path('api/bajas/',         include('bajas.urls')),
    path('api/actividades/',   include('actividades.urls')),
    path('api/cursante/',      include('cursante.urls')),
    path('api/postulaciones/', include('postulaciones.urls')),
    path('api/competencias/',  include('competencias.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)