# cursante/urls.py
from django.urls import path
from .views import (
    CursanteInicioView,
    CursanteAsignaturasView,
    CursanteAsignaturaDetalleView,
    CursanteCalendarioView,
    CursanteCalificacionesView,
    CursanteHorariosView,
    CursantePerfilView,
)

urlpatterns = [
    path('inicio/',               CursanteInicioView.as_view()),
    path('asignaturas/',          CursanteAsignaturasView.as_view()),
    path('asignaturas/<int:pk>/', CursanteAsignaturaDetalleView.as_view()),
    path('calendario/',           CursanteCalendarioView.as_view()),
    path('calificaciones/',       CursanteCalificacionesView.as_view()),
    path('horarios/',             CursanteHorariosView.as_view()),
    path('perfil/',               CursantePerfilView.as_view()),
]