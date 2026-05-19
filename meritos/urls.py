from django.urls import path
from .views import MeritoListCreateView, MeritoDetailView

urlpatterns = [
    path('', MeritoListCreateView.as_view()),
    path('<int:pk>/', MeritoDetailView.as_view()),
]