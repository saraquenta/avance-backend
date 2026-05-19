from django.urls import path
from .views import BajaListCreateView, BajaDetailView, ConfirmarBajaView

urlpatterns = [
    path('', BajaListCreateView.as_view()),
    path('<int:pk>/', BajaDetailView.as_view()),
    path('<int:pk>/confirmar/', ConfirmarBajaView.as_view()),
]