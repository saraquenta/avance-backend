# evaluaciones/views.py — REEMPLAZAR COMPLETO
# Módulo 2: Ciclo Completo de Retroalimentación
import requests as http_requests
from datetime import date
from django.db.models import Avg, Count, Q, Min, Max
from django.http import FileResponse
from rest_framework import generics, status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import CategoriaEvaluacion, Evaluacion, CriterioEvaluacion, DetalleEvaluacion
from .serializers import (
    CategoriaSerializer, EvaluacionSerializer,
    CrearEvaluacionSerializer, RadarCompetenciasSerializer,
)
from .reportes import reporte_individual, reporte_general


# ── Configuración y Listado ──────────────────────────────────────────────────

class CategoriasView(generics.ListAPIView):
    queryset = CategoriaEvaluacion.objects.prefetch_related('criterios').all()
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]


class EvaluacionListView(generics.ListAPIView):
    serializer_class = EvaluacionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Evaluacion.objects.select_related(
            'personal', 'evaluador'
        ).prefetch_related('detalles__criterio__categoria')
        personal_id = self.request.query_params.get('personal_id')
        if personal_id:
            qs = qs.filter(personal_id=personal_id)
        return qs


# ── MÓDULO 2 — Crear Evaluación con Retroalimentación Completa ──────────────

class CrearEvaluacionView(APIView):
    """
    POST /api/evaluaciones/crear/
    Crea la evaluación, calcula puntaje ponderado y retorna:
      - Comparación con evaluación anterior
      - Alerta si bajó 10+ puntos (trigger audio 220Hz en frontend)
      - Mérito auto-generado si puntaje >= 85 (trigger audio 880Hz)
      - Flag de riesgo de baja si tiene 2+ evaluaciones < 50
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
    # DEBUG TEMPORAL - borrar después
        import json
        print(f"\n===DEBUG=== puntajes raw: {request.data.get('puntajes')} | tipo: {type(request.data.get('puntajes'))}")
        print(f"===DEBUG=== todas las keys: {list(request.data.keys())}\n")
        serializer = CrearEvaluacionSerializer(
            data=request.data, context={'request': request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Guardar evaluación anterior ANTES de crear la nueva
        personal_id = serializer.validated_data['personal_id']
        from personal.models import PersonalMilitar
        try:
            personal = PersonalMilitar.objects.get(id=personal_id)
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)

        eval_anterior = (
            Evaluacion.objects
            .filter(personal=personal)
            .order_by('-fecha', '-id')
            .first()
        )
        puntaje_anterior = eval_anterior.puntaje_total if eval_anterior else None

        # Crear la evaluación
        evaluacion = serializer.save()

        # ── 1. Comparación y alerta de caída ────────────────────────────────
        alerta = None
        if puntaje_anterior is not None:
            diferencia = evaluacion.puntaje_total - puntaje_anterior
            if diferencia <= -10:
                alerta = {
                    'tipo':             'CAIDA_CRITICA',
                    'diferencia':       round(diferencia, 1),
                    'puntaje_anterior': puntaje_anterior,
                    'puntaje_nuevo':    evaluacion.puntaje_total,
                    'mensaje':          f'Caída de {abs(diferencia):.1f} pts respecto a la evaluación anterior.',
                    'frecuencia_hz':    220,     # Web Audio API en frontend
                }

        # ── 2. Mérito automático si puntaje >= 85 ───────────────────────────
        merito_generado = None
        if evaluacion.puntaje_total >= 85:
            try:
                from meritos.models import Merito
                merito = Merito.objects.create(
                    cursante      = personal,
                    tipo_merito   = 'Excelencia Académica',
                    gestion       = evaluacion.fecha.year,
                    justificacion = (
                        f'Puntaje sobresaliente de {evaluacion.puntaje_total} pts '
                        f'en el período "{evaluacion.periodo}". '
                        f'Evaluado por: {request.user.get_full_name() or request.user.username}.'
                    ),
                    otorgado_por  = request.user,
                )
                merito_generado = {
                    'id':      merito.id,
                    'tipo':    merito.tipo_merito,
                    'puntaje': evaluacion.puntaje_total,
                    'mensaje': f'¡Mérito de Excelencia Académica otorgado automáticamente!',
                    'frecuencia_hz': 880,    # Web Audio API en frontend
                }
            except Exception:
                pass  # Si meritos no está disponible, seguir sin error

        # ── 3. Riesgo de baja (2+ evaluaciones < 50) ────────────────────────
        evals_bajas = Evaluacion.objects.filter(
            personal=personal, puntaje_total__lt=50
        ).count()
        riesgo_baja = evals_bajas >= 2

        # ── 4. Competencias actualizadas (para animar Radar3D) ───────────────
        detalles_actuales = (
            DetalleEvaluacion.objects
            .filter(evaluacion=evaluacion)
            .select_related('criterio', 'criterio__categoria')
        )
        competencias_nuevas = RadarCompetenciasSerializer(
            detalles_actuales, many=True
        ).data

        competencias_anteriores = []
        if eval_anterior:
            det_ant = (
                DetalleEvaluacion.objects
                .filter(evaluacion=eval_anterior)
                .select_related('criterio', 'criterio__categoria')
            )
            competencias_anteriores = RadarCompetenciasSerializer(
                det_ant, many=True
            ).data

        return Response({
            'evaluacion':             EvaluacionSerializer(evaluacion).data,
            'puntaje_anterior':       puntaje_anterior,
            'alerta':                 alerta,
            'merito_generado':        merito_generado,
            'riesgo_baja':            riesgo_baja,
            'evaluaciones_bajas':     evals_bajas,
            'competencias_nuevas':    competencias_nuevas,
            'competencias_anteriores':competencias_anteriores,
        }, status=status.HTTP_201_CREATED)


class EvaluacionDetailView(generics.RetrieveDestroyAPIView):
    queryset = Evaluacion.objects.all()
    serializer_class = EvaluacionSerializer
    permission_classes = [IsAuthenticated]


# ── Dashboard ────────────────────────────────────────────────────────────────

class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from personal.models import PersonalMilitar
        personal_activo   = PersonalMilitar.objects.filter(estado='ACTIVO').count()
        mes_actual        = date.today().month
        evaluaciones_mes  = Evaluacion.objects.filter(fecha__month=mes_actual).count()
        promedio = Evaluacion.objects.aggregate(avg=Avg('puntaje_total'))['avg']
        promedio_general  = round(promedio, 1) if promedio else 0
        niveles = Evaluacion.objects.aggregate(
            EXCELENTE=Count('id', filter=Q(puntaje_total__gte=85)),
            BUENO    =Count('id', filter=Q(puntaje_total__gte=70, puntaje_total__lt=85)),
            REGULAR  =Count('id', filter=Q(puntaje_total__gte=50, puntaje_total__lt=70)),
            CRITICO  =Count('id', filter=Q(puntaje_total__lt=50))
        )
        alertas  = niveles['CRITICO']
        recientes = Evaluacion.objects.select_related('personal').order_by('-fecha')[:5]
        recientes_data = [
            {'personal': str(ev.personal), 'puntaje': ev.puntaje_total,
             'fecha': str(ev.fecha), 'periodo': ev.periodo}
            for ev in recientes
        ]
        return Response({
            'personal_activo': personal_activo,
            'evaluaciones_mes': evaluaciones_mes,
            'promedio_general': promedio_general,
            'alertas': alertas, 'niveles': niveles,
            'recientes': recientes_data,
        })


# ── Reportes PDF ─────────────────────────────────────────────────────────────

class ReporteIndividualView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from personal.models import PersonalMilitar
        try:
            personal     = PersonalMilitar.objects.get(id=pk)
            evaluaciones = Evaluacion.objects.filter(
                personal=personal
            ).prefetch_related('detalles__criterio__categoria').order_by('-fecha')
            buffer = reporte_individual(personal, evaluaciones)
            return FileResponse(
                buffer, as_attachment=True,
                filename=f'reporte_{personal.apellido}_{personal.nombre}.pdf',
                content_type='application/pdf'
            )
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)


class ReporteGeneralView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from personal.models import PersonalMilitar
        personal_list     = list(PersonalMilitar.objects.filter(estado='ACTIVO'))
        evaluaciones_list = list(Evaluacion.objects.select_related('personal').all())
        buffer = reporte_general(personal_list, evaluaciones_list)
        return FileResponse(
            buffer, as_attachment=True,
            filename='reporte_general_unidad.pdf',
            content_type='application/pdf'
        )


# ── API Externa (Clima) ──────────────────────────────────────────────────────

class ClimaBoliviaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=-16.5&longitude=-68.15"
            "&current=temperature_2m,windspeed_10m,weathercode"
            "&daily=temperature_2m_max,temperature_2m_min"
            "&timezone=America%2FLa_Paz&forecast_days=3"
        )
        try:
            resp = http_requests.get(url, timeout=10)
            resp.raise_for_status()
            datos  = resp.json()
            actual = datos.get('current', {})
            diario = datos.get('daily', {})
            return Response({
                'fuente': 'Open-Meteo API', 'ciudad': 'La Paz, Bolivia',
                'actual': {
                    'temperatura_c': actual.get('temperature_2m'),
                    'viento_kmh':    actual.get('windspeed_10m'),
                    'codigo_clima':  actual.get('weathercode'),
                },
                'pronostico_3_dias': [
                    {'fecha': diario['time'][i],
                     'temp_max': diario['temperature_2m_max'][i],
                     'temp_min': diario['temperature_2m_min'][i]}
                    for i in range(len(diario.get('time', [])))
                ],
            })
        except Exception as e:
            return Response({'error': str(e)}, status=503)


# ── Competencias / Radar 3D ──────────────────────────────────────────────────

class CompetenciasPersonalView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from personal.models import PersonalMilitar
        try:
            personal = PersonalMilitar.objects.get(id=pk)
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)

        ultima = (
            Evaluacion.objects.filter(personal=personal)
            .order_by('-fecha', '-id').first()
        )

        if ultima:
            detalles = (
                DetalleEvaluacion.objects.filter(evaluacion=ultima)
                .select_related('criterio', 'criterio__categoria')
            )
            competencias_data = RadarCompetenciasSerializer(detalles, many=True).data
            puntaje_total = ultima.puntaje_total
            fecha_ultima  = str(ultima.fecha)
            fuente        = 'evaluaciones'
        else:
            competencias_data = []
            puntaje_total     = 0
            fecha_ultima      = None
            fuente            = 'sin_datos'
            try:
                from postulaciones.models import Postulante
                postulante = Postulante.objects.filter(
                    personal_creado=personal
                ).select_related('evaluacion_postulante').first()
                if postulante and hasattr(postulante, 'evaluacion_postulante'):
                    ev = postulante.evaluacion_postulante
                    competencias_data = [
                        {'nombre': 'Resistencia',    'puntaje': ev.resistencia,    'categoria': 'Físico'},
                        {'nombre': 'Fuerza',         'puntaje': ev.fuerza,         'categoria': 'Físico'},
                        {'nombre': 'Velocidad',      'puntaje': ev.velocidad,      'categoria': 'Físico'},
                        {'nombre': 'Técnica Básica', 'puntaje': ev.tecnica_basica, 'categoria': 'Técnico'},
                        {'nombre': 'Coordinación',   'puntaje': ev.coordinacion,   'categoria': 'Técnico'},
                        {'nombre': 'Precisión',      'puntaje': ev.precision,      'categoria': 'Técnico'},
                        {'nombre': 'Disciplina',     'puntaje': ev.disciplina,     'categoria': 'Actitud'},
                        {'nombre': 'Actitud',        'puntaje': ev.actitud,        'categoria': 'Actitud'},
                        {'nombre': 'Trabajo Equipo', 'puntaje': ev.trabajo_equipo, 'categoria': 'Actitud'},
                    ]
                    puntaje_total = ev.puntaje_total
                    fecha_ultima  = str(postulante.fecha_postulacion.date())
                    fuente        = 'postulaciones'
            except Exception:
                pass

        return Response({
            'personal':           str(personal),
            'total_evaluaciones': Evaluacion.objects.filter(personal=personal).count(),
            'ultima_evaluacion':  fecha_ultima,
            'puntaje_total':      puntaje_total,
            'competencias':       competencias_data,
            'fuente':             fuente,
        })


# ── Sprint 4 views ───────────────────────────────────────────────────────────

class HistorialProgresoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from personal.models import PersonalMilitar
        try:
            personal = PersonalMilitar.objects.get(id=pk)
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)

        limite      = int(request.query_params.get('limite', 20))
        evaluaciones = Evaluacion.objects.filter(personal=personal).order_by('fecha')[:limite]
        meta        = float(request.query_params.get('meta', 75.0))

        historial = []
        for ev in evaluaciones:
            nivel = ('EXCELENTE' if ev.puntaje_total >= 85 else
                     'BUENO'     if ev.puntaje_total >= 70 else
                     'REGULAR'   if ev.puntaje_total >= 50 else 'CRITICO')
            historial.append({
                'id': ev.id, 'fecha': str(ev.fecha),
                'periodo': ev.periodo, 'puntaje': ev.puntaje_total, 'nivel': nivel,
            })

        return Response({
            'personal_id': pk, 'personal_nombre': str(personal),
            'historial': historial, 'meta': meta,
        })


class TecnicasMultimediaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from personal.models import PersonalMilitar
        try:
            personal = PersonalMilitar.objects.get(id=pk)
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)

        criterios = CriterioEvaluacion.objects.select_related('categoria').all()
        tecnicas  = []
        for criterio in criterios:
            promedio = DetalleEvaluacion.objects.filter(
                evaluacion__personal=personal, criterio=criterio
            ).aggregate(avg=Avg('puntaje'))['avg']
            puntaje = round(promedio, 1) if promedio else 0
            tecnicas.append({
                'criterio_id': criterio.id, 'nombre': criterio.nombre,
                'categoria': criterio.categoria.nombre, 'puntaje': puntaje,
                'video_file': 'tecnica_general.mp4', 'prioridad': puntaje < 60,
            })
        tecnicas.sort(key=lambda x: x['puntaje'])
        return Response({'tecnicas': tecnicas})


_META_GLOBAL = {'valor': 75.0}

class MetaDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({'meta': _META_GLOBAL['valor']})

    def post(self, request):
        if not request.user.is_staff:
            return Response({'error': 'Solo admin'}, status=403)
        _META_GLOBAL['valor'] = float(request.data.get('meta', 75.0))
        return Response({'mensaje': 'Meta actualizada', 'meta': _META_GLOBAL['valor']})


class VistaVistoMultimediaView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response({'status': 'visto'})


# ════════════════════════════════════════════════════════════════════════════
# MÓDULO 2 — Vistas Nuevas
# ════════════════════════════════════════════════════════════════════════════

class AlertasRiesgosBajaView(APIView):
    """
    GET /api/evaluaciones/alertas-baja/
    Cursantes con 2+ evaluaciones por debajo de 50 puntos → riesgo de baja.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from personal.models import PersonalMilitar
        from bajas.models import Baja

        personal_activo = PersonalMilitar.objects.filter(estado='ACTIVO')
        alertas = []

        for p in personal_activo:
            evals_bajas = Evaluacion.objects.filter(
                personal=p, puntaje_total__lt=50
            ).order_by('-fecha')
            if evals_bajas.count() < 2:
                continue

            todas  = Evaluacion.objects.filter(personal=p)
            prom   = todas.aggregate(avg=Avg('puntaje_total'))['avg'] or 0
            ya_baja = Baja.objects.filter(
                cursante=p, estado__in=['Pendiente', 'Confirmada']
            ).exists()

            alertas.append({
                'personal_id':             p.id,
                'nombre':                  f'{p.apellido} {p.nombre}',
                'rango':                   p.rango,
                'especialidad':            p.especialidad,
                'total_evals_bajas':       evals_bajas.count(),
                'promedio_general':        round(prom, 1),
                'ultima_eval_baja_fecha':  str(evals_bajas.first().fecha),
                'ultima_eval_baja_puntaje':evals_bajas.first().puntaje_total,
                'puntajes_bajos': [
                    {'fecha': str(e.fecha), 'puntaje': e.puntaje_total, 'periodo': e.periodo}
                    for e in evals_bajas[:5]
                ],
                'ya_propuesto': ya_baja,
            })

        alertas.sort(key=lambda x: x['total_evals_bajas'], reverse=True)
        return Response(alertas)


class PropuestaBajaDesdeEvaluacionView(APIView):
    """
    POST /api/evaluaciones/proponer-baja/
    Admin propone una baja para un cursante en riesgo.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from personal.models import PersonalMilitar
        from bajas.models import Baja

        personal_id   = request.data.get('personal_id')
        observaciones = request.data.get('observaciones', '')

        try:
            personal = PersonalMilitar.objects.get(id=personal_id)
        except PersonalMilitar.DoesNotExist:
            return Response({'error': 'Personal no encontrado'}, status=404)

        # Verificar si ya tiene baja pendiente
        existente = Baja.objects.filter(
            cursante=personal, estado='Pendiente'
        ).first()
        if existente:
            return Response(
                {'error': 'Ya tiene una propuesta de baja pendiente.', 'baja_id': existente.id},
                status=400
            )

        # Contar evaluaciones bajas
        n_bajas = Evaluacion.objects.filter(
            personal=personal, puntaje_total__lt=50
        ).count()

        baja = Baja.objects.create(
            cursante      = personal,
            motivo        = 'Bajo Rendimiento',
            fecha_baja    = date.today().isoformat(),
            observaciones = observaciones or (
                f'Propuesta automática del sistema: el cursante acumuló '
                f'{n_bajas} evaluaciones con puntaje menor a 50 puntos.'
            ),
            estado        = 'Pendiente',
        )

        return Response({
            'mensaje':  f'Propuesta de baja registrada para {personal}',
            'baja_id':  baja.id,
            'estado':   'Pendiente confirmación del Comandante',
        }, status=201)


class MeritosDestacadosView(APIView):
    """
    GET /api/evaluaciones/meritos-destacados/
    TOP cursantes por méritos (para el panel CV de Méritos).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from personal.models import PersonalMilitar
        from meritos.models import Merito

        personal_list = PersonalMilitar.objects.filter(estado='ACTIVO')
        resultado     = []

        for p in personal_list:
            meritos = Merito.objects.filter(cursante=p).order_by('-fecha')
            if not meritos.exists():
                continue

            evaluaciones = Evaluacion.objects.filter(personal=p)
            prom = evaluaciones.aggregate(avg=Avg('puntaje_total'))['avg'] or 0

            # Mejor evaluación
            mejor = evaluaciones.order_by('-puntaje_total').first()

            resultado.append({
                'id':                  p.id,
                'nombre':              p.nombre,
                'apellido':            p.apellido,
                'rango':               p.rango,
                'especialidad':        p.especialidad,
                'promedio':            round(prom, 1),
                'total_evaluaciones':  evaluaciones.count(),
                'mejor_puntaje':       mejor.puntaje_total if mejor else 0,
                'mejor_periodo':       mejor.periodo if mejor else '',
                'total_meritos':       meritos.count(),
                'meritos': [
                    {
                        'id':            m.id,
                        'tipo':          m.tipo_merito,
                        'gestion':       m.gestion,
                        'justificacion': m.justificacion,
                        'fecha':         str(m.fecha),
                        'otorgado_por':  m.otorgado_por.get_full_name() if m.otorgado_por else 'Sistema',
                    }
                    for m in meritos
                ],
            })

        resultado.sort(key=lambda x: (-x['total_meritos'], -x['promedio']))
        return Response(resultado)


class ReportePorCategoriaView(APIView):
    """
    GET /api/evaluaciones/reporte-disciplina/
    Reporte por categoría de evaluación: docente evaluador, nota mín/máx,
    quién las obtuvo → insumo para propuestas de baja y méritos.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        categorias = CategoriaEvaluacion.objects.prefetch_related('criterios').all()
        resultado  = []

        for cat in categorias:
            detalles = (
                DetalleEvaluacion.objects
                .filter(criterio__categoria=cat)
                .select_related(
                    'criterio',
                    'evaluacion', 'evaluacion__personal',
                    'evaluacion__evaluador',
                )
            )
            if not detalles.exists():
                continue

            stats = detalles.aggregate(
                avg=Avg('puntaje'),
                min_p=Min('puntaje'),
                max_p=Max('puntaje'),
            )

            det_min = detalles.order_by('puntaje').first()
            det_max = detalles.order_by('-puntaje').first()

            # Evaluadores que participaron en esta categoría
            evaluadores = list(
                detalles
                .values_list(
                    'evaluacion__evaluador__first_name',
                    'evaluacion__evaluador__last_name',
                    'evaluacion__evaluador__username',
                )
                .distinct()
            )
            evaluadores_fmt = [
                f'{fn} {ln}'.strip() or usr
                for fn, ln, usr in evaluadores if fn or ln or usr
            ]

            resultado.append({
                'categoria_id':     cat.id,
                'categoria_nombre': cat.nombre,
                'categoria_peso':   cat.peso,
                'promedio':         round(stats['avg'] or 0, 1),
                'puntaje_minimo':   round(stats['min_p'] or 0, 1),
                'puntaje_maximo':   round(stats['max_p'] or 0, 1),
                'evaluadores':      list(set(evaluadores_fmt)),
                'total_registros':  detalles.count(),
                'peor_puntaje': {
                    'puntaje':   det_min.puntaje,
                    'personal':  str(det_min.evaluacion.personal),
                    'criterio':  det_min.criterio.nombre,
                    'evaluador': (
                        det_min.evaluacion.evaluador.get_full_name()
                        if det_min.evaluacion.evaluador else 'N/A'
                    ),
                    'periodo':   det_min.evaluacion.periodo,
                    'fecha':     str(det_min.evaluacion.fecha),
                } if det_min else None,
                'mejor_puntaje': {
                    'puntaje':   det_max.puntaje,
                    'personal':  str(det_max.evaluacion.personal),
                    'criterio':  det_max.criterio.nombre,
                    'evaluador': (
                        det_max.evaluacion.evaluador.get_full_name()
                        if det_max.evaluacion.evaluador else 'N/A'
                    ),
                    'periodo':   det_max.evaluacion.periodo,
                    'fecha':     str(det_max.evaluacion.fecha),
                } if det_max else None,
                'criterios': [
                    {'nombre': cr.nombre, 'descripcion': cr.descripcion}
                    for cr in cat.criterios.all()
                ],
            })

        return Response(resultado)


class ConfirmarBajaComandanteView(APIView):
    """
    POST /api/evaluaciones/confirmar-baja/<pk>/
    El Comandante confirma o rechaza una propuesta de baja.
    Si confirma → el cursante pasa automáticamente a estado BAJA.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        from bajas.models import Baja
        accion = request.data.get('accion')  # 'confirmar' | 'rechazar'

        if accion not in ('confirmar', 'rechazar'):
            return Response(
                {'error': 'accion debe ser "confirmar" o "rechazar"'}, status=400
            )

        try:
            baja = Baja.objects.select_related('cursante').get(pk=pk)
        except Baja.DoesNotExist:
            return Response({'error': 'Baja no encontrada'}, status=404)

        if baja.estado != 'Pendiente':
            return Response(
                {'error': f'La baja ya fue procesada (estado: {baja.estado})'}, status=400
            )

        if accion == 'confirmar':
            baja.estado       = 'Confirmada'
            baja.aprobado_por = request.user
            baja.save()

            # Actualizar estado del cursante
            cursante = baja.cursante
            cursante.estado = 'BAJA'
            cursante.save()

            return Response({
                'mensaje':  f'Baja confirmada. {cursante} dado de baja de la EAME.',
                'personal': str(cursante),
                'baja_id':  baja.id,
            })
        else:
            baja.estado       = 'Rechazada'
            baja.aprobado_por = request.user
            baja.save()
            return Response({
                'mensaje': f'Propuesta de baja rechazada para {baja.cursante}.',
                'baja_id': baja.id,
            })


class PropuestasBajaPendientesView(APIView):
    """
    GET /api/evaluaciones/propuestas-baja/
    Lista de bajas pendientes de confirmación (para el Comandante).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from bajas.models import Baja
        from bajas.serializers import BajaSerializer

        pendientes = Baja.objects.filter(
            estado='Pendiente'
        ).select_related('cursante', 'aprobado_por').order_by('-creado_en')

        data = BajaSerializer(pendientes, many=True).data
        return Response(data)
