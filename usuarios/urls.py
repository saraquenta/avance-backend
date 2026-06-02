from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    LoginView,
    LogoutView,
    GestionDocentesView,
    GestionDocenteDetailView,
)

urlpatterns = [
    # Auth
    path('login/',   LoginView.as_view(),        name='login'),
    path('logout/',  LogoutView.as_view(),        name='logout'),
    path('refresh/', TokenRefreshView.as_view(),  name='token_refresh'),

    # Gestión de docentes (solo Comandante)
    path('docentes/',        GestionDocentesView.as_view(),       name='docentes-list-create'),
    path('docentes/<int:pk>/', GestionDocenteDetailView.as_view(), name='docentes-detail'),
]