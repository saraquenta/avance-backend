# postulaciones/urls.py
from django.urls import path
from .views import (
    ConvocatoriaListCreateView,
    ConvocatoriaDetailView,
    PostulanteListCreateView,
    PostulanteDetailView,
    EvaluarPostulanteView,
    SeleccionarPostulantesView,
    EstadisticasConvocatoriaView,
)

urlpatterns = [
    # Convocatorias
    path('convocatorias/',
         ConvocatoriaListCreateView.as_view(),
         name='convocatoria-list'),
    path('convocatorias/<int:pk>/',
         ConvocatoriaDetailView.as_view(),
         name='convocatoria-detail'),

    # Postulantes de una convocatoria
    path('convocatorias/<int:convocatoria_id>/postulantes/',
         PostulanteListCreateView.as_view(),
         name='postulante-list'),
    path('postulantes/<int:pk>/',
         PostulanteDetailView.as_view(),
         name='postulante-detail'),

    # Acciones
    path('evaluar/',
         EvaluarPostulanteView.as_view(),
         name='evaluar-postulante'),
    path('seleccionar/',
         SeleccionarPostulantesView.as_view(),
         name='seleccionar-postulantes'),

    # Estadísticas para visualización 3D
    path('convocatorias/<int:convocatoria_id>/estadisticas/',
         EstadisticasConvocatoriaView.as_view(),
         name='estadisticas-convocatoria'),
]
