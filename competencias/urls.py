from django.urls import path
from .views import (
    CompetenciaListCreateView,
    CompetenciaDetailView,
    CandidatosMLView,
    ConfirmarEquipoView,
    NotificacionesCursanteView,
    RegistrarResultadoView,
    OtorgarCertificadoView,
    ResultadosCompetenciaView,
    EvaluacionesCursanteView,
    EnviarResultadosAdminView,
    AprobarResultadosComandanteView,
    CompetenciasAdminView,
    CompetidoresGraficoView,
)

app_name = 'competencias'

urlpatterns = [
    path('',                                    CompetenciaListCreateView.as_view(),        name='lista'),
    path('<int:pk>/',                            CompetenciaDetailView.as_view(),            name='detalle'),
    path('<int:pk>/candidatos-ml/',              CandidatosMLView.as_view(),                name='candidatos-ml'),
    path('<int:pk>/confirmar-equipo/',           ConfirmarEquipoView.as_view(),             name='confirmar-equipo'),
    path('<int:pk>/resultados/',                 ResultadosCompetenciaView.as_view(),        name='resultados'),
    path('<int:pk>/enviar-resultados/',          EnviarResultadosAdminView.as_view(),        name='enviar-resultados'),
    path('<int:pk>/aprobar-resultados/',         AprobarResultadosComandanteView.as_view(),  name='aprobar-resultados'),
    path('admin/',                               CompetenciasAdminView.as_view(),            name='admin-lista'),
    path('graficos-competidores/',               CompetidoresGraficoView.as_view(),          name='graficos'),
    path('notificaciones-cursante/',             NotificacionesCursanteView.as_view(),       name='notificaciones'),
    path('registrar-resultado/',                 RegistrarResultadoView.as_view(),           name='registrar-resultado'),
    path('otorgar-certificado/<int:resultado_id>/', OtorgarCertificadoView.as_view(),        name='otorgar-certificado'),
    path('mis-evaluaciones/',                    EvaluacionesCursanteView.as_view(),         name='mis-evaluaciones'),
]