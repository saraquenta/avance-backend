from django.urls import path
from .views import ActividadListCreateView, ActividadDetailView

urlpatterns = [
    path('', ActividadListCreateView.as_view()),
    path('<int:pk>/', ActividadDetailView.as_view()),
]# actividades/urls.py
from django.urls import path
from .views import (
    ActividadListCreateView, ActividadDetailView,
    AnuncioListCreateView, AnuncioDetailView,
    HorarioListCreateView, HorarioDetailView,
)

urlpatterns = [
    path('', ActividadListCreateView.as_view()),
    path('<int:pk>/', ActividadDetailView.as_view()),
    path('anuncios/', AnuncioListCreateView.as_view()),
    path('anuncios/<int:pk>/', AnuncioDetailView.as_view()),
    path('horarios/', HorarioListCreateView.as_view()),
    path('horarios/<int:pk>/', HorarioDetailView.as_view()),
]