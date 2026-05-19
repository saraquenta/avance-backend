# evaluaciones/urls.py — VERSIÓN CORREGIDA
from .views_formacion import PerfilFormacionView, ChatbotFormacionView, MarcarVideoVistoView
from django.urls import path
from .views import (
    CategoriasView,
    EvaluacionListView,
    CrearEvaluacionView,
    EvaluacionDetailView,
    DashboardStatsView,
    ReporteIndividualView,
    ReporteGeneralView,
    ClimaBoliviaView,
    CompetenciasPersonalView,
    HistorialProgresoView,
    TecnicasMultimediaView,
    MetaDashboardView,
    VistaVistoMultimediaView,
    # ── Módulo 2 ─────────────────────────────────────────────────
    AlertasRiesgosBajaView,
    PropuestaBajaDesdeEvaluacionView,
    MeritosDestacadosView,
    ReportePorCategoriaView,
    ConfirmarBajaComandanteView,
    PropuestasBajaPendientesView,
)

app_name = 'evaluaciones'

urlpatterns = [
    # ── Base ────────────────────────────────────────────────────
    path('',                        EvaluacionListView.as_view(),     name='evaluaciones-list'),
    path('crear/',                  CrearEvaluacionView.as_view(),    name='evaluaciones-crear'),
    path('<int:pk>/',               EvaluacionDetailView.as_view(),   name='evaluaciones-detail'),
    path('categorias/',             CategoriasView.as_view(),         name='categorias-list'),

    # ── Dashboard ───────────────────────────────────────────────
    path('dashboard/stats/',        DashboardStatsView.as_view(),     name='dashboard-stats'),
    path('competencias/<int:pk>/',  CompetenciasPersonalView.as_view(),name='competencias-personal'),

    # ── Reportes PDF ────────────────────────────────────────────
    path('reporte/individual/<int:pk>/', ReporteIndividualView.as_view(), name='reporte-individual'),
    path('reporte/general/',             ReporteGeneralView.as_view(),    name='reporte-general'),

    # ── API externa ─────────────────────────────────────────────
    path('clima-bolivia/',          ClimaBoliviaView.as_view(),       name='clima-bolivia'),

    # ── Sprint 4 ────────────────────────────────────────────────
    path('historial/<int:pk>/',          HistorialProgresoView.as_view(),  name='historial-progreso'),
    path('tecnicas-multimedia/<int:pk>/',TecnicasMultimediaView.as_view(), name='tecnicas-multimedia'),
    path('meta/',                        MetaDashboardView.as_view(),      name='meta-dashboard'),
    path('multimedia/visto/',            VistaVistoMultimediaView.as_view(),name='multimedia-visto'),

    # ── Módulo 2 ────────────────────────────────────────────────
    path('alertas-baja/',            AlertasRiesgosBajaView.as_view(),           name='alertas-baja'),
    path('proponer-baja/',           PropuestaBajaDesdeEvaluacionView.as_view(), name='proponer-baja'),
    path('meritos-destacados/',      MeritosDestacadosView.as_view(),            name='meritos-destacados'),
    path('reporte-disciplina/',      ReportePorCategoriaView.as_view(),          name='reporte-disciplina'),
    path('confirmar-baja/<int:pk>/', ConfirmarBajaComandanteView.as_view(),      name='confirmar-baja'),
    path('propuestas-baja/',         PropuestasBajaPendientesView.as_view(),     name='propuestas-baja'),
    path('formacion/',           PerfilFormacionView.as_view()),
    path('chatbot/',             ChatbotFormacionView.as_view()),
    path('marcar-video-visto/',  MarcarVideoVistoView.as_view()),
]