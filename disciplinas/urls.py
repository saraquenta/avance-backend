from django.urls import path
from .views import (
    DisciplinaListCreateView,
    DisciplinaDetailView,
    DocentesDisponiblesView,
    PesoTotalView,
    TareaMaterialListCreateView,
    TareaMaterialDetailView,
)

urlpatterns = [
    # Disciplinas
    path('',                  DisciplinaListCreateView.as_view(), name='disciplina-list-create'),
    path('<int:pk>/',         DisciplinaDetailView.as_view(),     name='disciplina-detail'),
    path('docentes/',         DocentesDisponiblesView.as_view(),  name='docentes-disponibles'),
    path('peso-total/',       PesoTotalView.as_view(),            name='peso-total'),

    # Tareas y materiales
    path('materiales/',       TareaMaterialListCreateView.as_view(), name='tareamaterial-list-create'),
    path('materiales/<int:pk>/', TareaMaterialDetailView.as_view(), name='tareamaterial-detail'),
]