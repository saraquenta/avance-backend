import math
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import transaction

from .models import Competencia, ParticipanteCompetencia, ResultadoCompetencia
from .serializers import CompetenciaSerializer


# ── ML ───────────────────────────────────────────────────────────────────────
def _cosine_similarity(vec_a, vec_b):
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    ma  = math.sqrt(sum(x**2 for x in vec_a))
    mb  = math.sqrt(sum(x**2 for x in vec_b))
    return 0.0 if ma * mb == 0 else dot / (ma * mb)


def _vector_personal(personal):
    from evaluaciones.models import CategoriaEvaluacion, Evaluacion, DetalleEvaluacion
    from django.db.models import Avg
    categorias = list(CategoriaEvaluacion.objects.order_by('id'))
    if not categorias:
        return []
    evals = list(Evaluacion.objects.filter(personal=personal).order_by('-fecha')[:5])
    if not evals:
        return [0.0] * len(categorias)
    vector = []
    for cat in categorias:
        dets = DetalleEvaluacion.objects.filter(evaluacion__in=evals, criterio__categoria=cat)
        vector.append(round(dets.aggregate(p=Avg('puntaje'))['p'] or 0, 2) if dets.exists() else 0.0)
    return vector


def _sugerir_candidatos(competencia):
    from personal.models import PersonalMilitar
    candidatos = []
    for p in PersonalMilitar.objects.filter(estado='ACTIVO'):
        vec = _vector_personal(p)
        if not vec:
            continue
        sim = round(_cosine_similarity(vec, [100.0] * len(vec)) * 100, 2)
        candidatos.append({
            'personal_id':  p.id,
            'nombre':       f'{p.apellido} {p.nombre}',
            'rango':        p.rango,
            'especialidad': p.especialidad,
            'similitud_ml': sim,
            'promedio':     round(sum(vec) / len(vec), 2),
            'vector':       vec,
        })
    candidatos.sort(key=lambda x: x['similitud_ml'], reverse=True)
    return candidatos[:competencia.cupo * 2]


def _get_personal_from_user(user):
    from personal.models import PersonalMilitar
    for method in [
        lambda: PersonalMilitar.objects.get(usuario=user),
        lambda: user.personalmilitar,
        lambda: user.personal,
        lambda: PersonalMilitar.objects.filter(
            nombre__icontains=user.first_name,
            apellido__icontains=user.last_name,
        ).first(),
    ]:
        try:
            p = method()
            if p:
                return p
        except Exception:
            pass
    return None


def _get_video_url(resultado, request):
    """Obtiene URL del video de forma segura."""
    # 1. FileField (archivo subido)
    try:
        if resultado.video_actuacion:
            return request.build_absolute_uri(resultado.video_actuacion.url)
    except Exception:
        pass
    # 2. Campo texto URL (YouTube, Drive)
    try:
        v = getattr(resultado, 'video_url_texto', '') or ''
        if v:
            return v
    except Exception:
        pass
    return ''


def _resultado_data(r, request):
    """Serializa ResultadoCompetencia con video y fotos de forma segura."""
    video_url = _get_video_url(r, request)
    fotos = []
    try:
        raw = getattr(r, 'fotos_evidencia', None)
        if raw:
            fotos = raw if isinstance(raw, list) else []
    except Exception:
        pass
    return {
        'id':                   r.id,
        'posicion':             r.posicion,
        'puntaje_jueces':       r.puntaje_jueces,
        'notas':                r.notas or '',
        'marcadores':           r.marcadores or [],
        'video_url':            video_url,
        'tiene_video':          bool(video_url),
        'fotos':                fotos,
        'certificado_otorgado': r.certificado_otorgado,
    }


# ── CRUD ─────────────────────────────────────────────────────────────────────
class CompetenciaListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        comps = Competencia.objects.prefetch_related('disciplinas', 'participantes').all()
        return Response(CompetenciaSerializer(comps, many=True).data)

    def post(self, request):
        ser = CompetenciaSerializer(data=request.data)
        if ser.is_valid():
            return Response(CompetenciaSerializer(ser.save(creado_por=request.user)).data, status=201)
        return Response(ser.errors, status=400)


class CompetenciaDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            comp = Competencia.objects.prefetch_related(
                'participantes__personal', 'participantes__resultado'
            ).get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        return Response(CompetenciaSerializer(comp).data)

    def patch(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        ser = CompetenciaSerializer(comp, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(ser.data)
        return Response(ser.errors, status=400)


class CandidatosMLView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        candidatos  = _sugerir_candidatos(comp)
        confirmados = set(
            ParticipanteCompetencia.objects.filter(competencia=comp, confirmado=True)
            .values_list('personal_id', flat=True)
        )
        for c in candidatos:
            c['ya_confirmado'] = c['personal_id'] in confirmados
        return Response({'competencia': CompetenciaSerializer(comp).data, 'candidatos': candidatos})


class ConfirmarEquipoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        personal_ids    = request.data.get('personal_ids', [])
        similitudes_map = request.data.get('similitudes', {})
        with transaction.atomic():
            for pid in personal_ids:
                par, _ = ParticipanteCompetencia.objects.get_or_create(
                    competencia=comp, personal_id=pid,
                    defaults={'similitud_ml': similitudes_map.get(str(pid), 0)},
                )
                par.confirmado         = True
                par.clasificado        = True
                par.notificado         = False
                par.fecha_confirmacion = timezone.now()
                par.save()
        return Response({
            'mensaje':     f'{len(personal_ids)} participantes confirmados.',
            'competencia': CompetenciaSerializer(comp).data,
        })


class NotificacionesCursanteView(APIView):
    """
    GET: Lista notificaciones del cursante logueado.
    POST: Marca una notificación como leída.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = _get_personal_from_user(request.user)
        if not personal:
            return Response({
                'notificaciones': [],
                'debug': f'No se encontró PersonalMilitar para {request.user.username}',
            })
        participaciones = ParticipanteCompetencia.objects.filter(
            personal=personal, clasificado=True
        ).select_related('competencia')

        notifs = []
        for p in participaciones:
            tiene_res = False
            cert      = False
            try:
                # Sólo accedemos a los campos que existían antes de la migración
                res       = ResultadoCompetencia.objects.get(participante=p)
                tiene_res = True
                cert      = res.certificado_otorgado
            except ResultadoCompetencia.DoesNotExist:
                pass
            except Exception:
                # Si la tabla falla por algún campo, al menos mostramos la notificación
                pass

            notifs.append({
                'id':              p.id,
                'competencia_id':  p.competencia.id,
                'nombre':          p.competencia.nombre,
                'tipo':            p.competencia.tipo,
                'fecha':           str(p.competencia.fecha),
                'sede':            p.competencia.sede,
                'similitud_ml':    p.similitud_ml,
                'ya_notificado':   p.notificado,
                'tiene_resultado': tiene_res,
                'certificado':     cert,
                'comp_finalizada': p.competencia.estado == 'FINALIZADA',
            })
        return Response({'notificaciones': notifs})

    def post(self, request):
        try:
            p = ParticipanteCompetencia.objects.get(id=request.data.get('participante_id'))
            p.notificado = True
            p.save()
        except ParticipanteCompetencia.DoesNotExist:
            pass
        return Response({'ok': True})


class RegistrarResultadoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import json
        try:
            part = ParticipanteCompetencia.objects.get(id=request.data.get('participante_id'))
        except ParticipanteCompetencia.DoesNotExist:
            return Response({'error': 'Participante no encontrado'}, status=404)

        resultado, _ = ResultadoCompetencia.objects.get_or_create(
            participante=part, defaults={'registrado_por': request.user}
        )

        if request.data.get('posicion') not in (None, ''):
            resultado.posicion = int(request.data.get('posicion'))
        if request.data.get('puntaje_jueces') not in (None, ''):
            resultado.puntaje_jueces = float(request.data.get('puntaje_jueces'))

        resultado.notas = request.data.get('notas', resultado.notas or '')

        # Marcadores
        marcadores = request.data.get('marcadores', resultado.marcadores)
        if isinstance(marcadores, str):
            try:
                marcadores = json.loads(marcadores)
            except Exception:
                marcadores = []
        resultado.marcadores = marcadores

        # Video archivo subido
        if 'video_actuacion' in request.FILES:
            resultado.video_actuacion = request.FILES['video_actuacion']

        # Video URL texto (YouTube, Drive)
        try:
            video_url_texto = request.data.get('video_url_texto', '')
            if video_url_texto and hasattr(resultado, 'video_url_texto'):
                resultado.video_url_texto = video_url_texto
        except Exception:
            pass

        # Fotos evidencia (JSON)
        try:
            fotos_raw = request.data.get('fotos_evidencia', '')
            if fotos_raw and hasattr(resultado, 'fotos_evidencia'):
                if isinstance(fotos_raw, str):
                    try:
                        fotos = json.loads(fotos_raw)
                    except Exception:
                        fotos = []
                elif isinstance(fotos_raw, list):
                    fotos = fotos_raw
                else:
                    fotos = []
                if fotos:
                    resultado.fotos_evidencia = fotos
        except Exception:
            pass

        resultado.save()

        # Mérito automático pos 1-3
        if resultado.posicion and resultado.posicion <= 3:
            try:
                from meritos.models import Merito
                if not Merito.objects.filter(
                    cursante=part.personal, tipo_merito='Competencia',
                    justificacion__icontains=part.competencia.nombre,
                ).exists():
                    Merito.objects.create(
                        cursante=part.personal, tipo_merito='Competencia',
                        gestion=part.competencia.fecha.year,
                        justificacion=f'Posición #{resultado.posicion} en "{part.competencia.nombre}".',
                        otorgado_por=request.user,
                    )
            except Exception:
                pass

        return Response(_resultado_data(resultado, request))


class OtorgarCertificadoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, resultado_id):
        try:
            res = ResultadoCompetencia.objects.select_related(
                'participante__personal', 'participante__competencia'
            ).get(id=resultado_id)
        except ResultadoCompetencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        res.certificado_otorgado = True
        res.save()
        res.participante.notificado = False
        res.participante.save()
        return Response({'mensaje': 'Certificado otorgado.', 'resultado_id': res.id})


class ResultadosCompetenciaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)

        participantes = ParticipanteCompetencia.objects.filter(
            competencia=comp, confirmado=True
        ).select_related('personal')

        data = []
        for p in participantes:
            from evaluaciones.models import Evaluacion
            evals_int = Evaluacion.objects.filter(personal=p.personal).order_by('-fecha')[:5]
            prom_int  = round(
                sum(ev.puntaje_total for ev in evals_int) / len(evals_int), 1
            ) if evals_int else 0

            item = {
                'participante_id': p.id,
                'personal_id':     p.personal.id,
                'nombre':          f'{p.personal.apellido} {p.personal.nombre}',
                'rango':           p.personal.rango,
                'similitud_ml':    p.similitud_ml,
                'puntaje_interno': prom_int,
                'tiene_resultado': False,
                'resultado':       None,
            }
            try:
                r  = p.resultado
                rd = _resultado_data(r, request)
                rd['puntaje_interno'] = prom_int
                rd['mejoro']          = (r.puntaje_jueces or 0) > prom_int
                item['tiene_resultado'] = True
                item['resultado']       = rd
            except ResultadoCompetencia.DoesNotExist:
                pass
            data.append(item)

        data.sort(key=lambda x: (x['resultado']['posicion'] or 999) if x['resultado'] else 999)
        return Response({'competencia': CompetenciaSerializer(comp).data, 'participantes': data})


class EvaluacionesCursanteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from evaluaciones.models import Evaluacion
        personal = _get_personal_from_user(request.user)
        if not personal:
            return Response({'semestres': [], 'personal': request.user.get_full_name()})
        evals     = Evaluacion.objects.filter(personal=personal).order_by('fecha')
        semestres = {}
        for ev in evals:
            periodo = ev.periodo or 'Sin período'
            if periodo not in semestres:
                semestres[periodo] = []
            semestres[periodo].append({
                'id':            ev.id,
                'fecha':         str(ev.fecha),
                'puntaje_total': ev.puntaje_total,
                'disciplina':    ev.disciplina.nombre if ev.disciplina else '—',
                'observaciones': ev.observaciones,
                'nivel': (
                    'EXCELENTE' if ev.puntaje_total >= 85 else
                    'BUENO'     if ev.puntaje_total >= 70 else
                    'REGULAR'   if ev.puntaje_total >= 50 else 'CRÍTICO'
                ),
            })
        return Response({
            'personal':  f'{personal.apellido} {personal.nombre}',
            'semestres': [
                {
                    'periodo':      k,
                    'evaluaciones': v,
                    'promedio':     round(sum(e['puntaje_total'] for e in v) / len(v), 1),
                }
                for k, v in semestres.items()
            ],
        })


class EnviarResultadosAdminView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        comp.estado = 'PENDIENTE_APROBACION'
        comp.save()
        return Response({'mensaje': 'Resultados enviados al Comandante.', 'estado': comp.estado})


class AprobarResultadosComandanteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            comp = Competencia.objects.get(pk=pk)
        except Competencia.DoesNotExist:
            return Response({'error': 'No encontrado'}, status=404)
        comp.estado = 'FINALIZADA'
        comp.save()
        notificados = 0
        for p in ParticipanteCompetencia.objects.filter(competencia=comp, confirmado=True):
            try:
                if p.resultado:
                    p.notificado = False
                    p.save()
                    notificados += 1
            except ResultadoCompetencia.DoesNotExist:
                pass
        return Response({
            'mensaje': f'Aprobado. {notificados} cursantes serán notificados.',
            'estado':  comp.estado,
        })


class CompetenciasAdminView(APIView):
    """Lista todas las competencias con resumen de resultados (para Biblioteca del Admin)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = []
        for comp in Competencia.objects.prefetch_related('participantes').all():
            parts   = comp.participantes.filter(confirmado=True)
            con_res = 0
            for p in parts:
                try:
                    # Acceso seguro — no falla si faltan columnas
                    ResultadoCompetencia.objects.get(participante=p)
                    con_res += 1
                except ResultadoCompetencia.DoesNotExist:
                    pass
                except Exception:
                    pass
            data.append({
                'id':                  comp.id,
                'nombre':              comp.nombre,
                'tipo':                comp.tipo,
                'fecha':               str(comp.fecha),
                'sede':                comp.sede,
                'estado':              comp.estado,
                'total_participantes': parts.count(),
                'con_resultado':       con_res,
                'completo':            parts.count() > 0 and con_res == parts.count(),
            })
        return Response(data)


class CompetidoresGraficoView(APIView):
    """Datos para gráficos de competidores (Gráficos S4)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from evaluaciones.models import Evaluacion
        competencias = Competencia.objects.filter(
            estado__in=['FINALIZADA', 'PENDIENTE_APROBACION']
        ).prefetch_related('participantes__personal')

        data = []
        for comp in competencias:
            for p in comp.participantes.filter(confirmado=True):
                try:
                    r = ResultadoCompetencia.objects.get(participante=p)
                except ResultadoCompetencia.DoesNotExist:
                    continue
                except Exception:
                    continue
                if not r.posicion and not r.puntaje_jueces:
                    continue
                personal  = p.personal
                evals_int = Evaluacion.objects.filter(
                    personal=personal, fecha__lt=comp.fecha
                ).order_by('-fecha')[:5]
                prom_int  = round(
                    sum(ev.puntaje_total for ev in evals_int) / len(evals_int), 1
                ) if evals_int else 0
                data.append({
                    'personal_id':        personal.id,
                    'nombre':             f'{personal.apellido} {personal.nombre}',
                    'rango':              personal.rango,
                    'competencia_id':     comp.id,
                    'competencia_nombre': comp.nombre,
                    'tipo':               comp.tipo,
                    'fecha':              str(comp.fecha),
                    'posicion':           r.posicion,
                    'puntaje_jueces':     r.puntaje_jueces,
                    'puntaje_interno':    prom_int,
                    'similitud_ml':       p.similitud_ml,
                    'certificado':        r.certificado_otorgado,
                    'mejoro':             (r.puntaje_jueces or 0) > prom_int,
                    'estado_comp':        comp.estado,
                })
        data.sort(key=lambda x: x.get('posicion') or 999)
        return Response(data)