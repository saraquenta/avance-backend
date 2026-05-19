from django.urls import path
from .views import DisciplinaListCreateView, DisciplinaDetailView
urlpatterns = [
     path('', DisciplinaListCreateView.as_view()),
     path('<int:pk>/', DisciplinaDetailView.as_view()),
]