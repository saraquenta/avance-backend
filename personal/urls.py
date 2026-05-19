from django.urls import path
from .views import PersonalListCreateView, PersonalDetailView

urlpatterns = [
    path('', PersonalListCreateView.as_view(), name='personal-list'),
    path('<int:pk>/', PersonalDetailView.as_view(), name='personal-detail'),
]