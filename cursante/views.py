# cursante/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg

from evaluaciones.models import Evaluacion, DetalleEvaluacion, CriterioEvaluacion
from disciplinas.models import Disciplina, TareaMaterial
from disciplinas.serializers import DisciplinaSerializer, TareaMaterialSerializer
from actividades.models import Actividad, Anuncio, Horario
from actividades.serializers import ActividadSerializer, AnuncioSerializer, HorarioSerializer


def get_personal(request):
    """Devuelve el PersonalMilitar vinculado al usuario autenticado."""
    usuario = request.user
    if not hasattr(usuario, 'personal_militar') or usuario.personal_militar is None:
        return None
    return usuario.personal_militar


# ══ INICIO — anuncios e info general ══════════════════════════════════
class CursanteInicioView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = get_personal(request)

        anuncios = Anuncio.objects.filter(estado__in=['activo', 'finalizado']).order_by('-destacado', '-creado_en')[:8]
        anuncios_data = AnuncioSerializer(anuncios, many=True).data

        actividades_proximas = Actividad.objects.filter(
            estado='Programada'
        ).order_by('fecha_fin')[:5]
        actividades_data = ActividadSerializer(actividades_proximas, many=True).data

        # Stats del cursante
        stats = {'promedio': 0, 'total_evaluaciones': 0, 'nivel': 'SIN DATOS'}
        if personal:
            evals = Evaluacion.objects.filter(personal=personal)
            total = evals.count()
            if total:
                prom = evals.aggregate(avg=Avg('puntaje_total'))['avg']
                prom = round(prom, 1)
                nivel = ('EXCELENTE' if prom >= 85 else 'BUENO' if prom >= 70
                         else 'REGULAR' if prom >= 50 else 'CRÍTICO')
                stats = {'promedio': prom, 'total_evaluaciones': total, 'nivel': nivel}

        return Response({
            'anuncios': anuncios_data,
            'actividades_proximas': actividades_data,
            'stats': stats,
            'personal': {
                'nombre':       personal.nombre if personal else request.user.first_name,
                'apellido':     personal.apellido if personal else request.user.last_name,
                'rango':        personal.rango if personal else '',
                'especialidad': personal.especialidad if personal else '',
            }
        })


# ══ MIS ASIGNATURAS ═══════════════════════════════════════════════════
class CursanteAsignaturasView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = get_personal(request)

        # Si el cursante tiene especialidad, filtramos su disciplina principal
        # Además mostramos todas las disciplinas activas (puede estar en varias)
        disciplinas = Disciplina.objects.filter(activo=True)

        result = []
        for d in disciplinas:
            # Promedio del cursante en esta disciplina (por criterios de su categoría)
            prom = 0
            if personal:
                # Buscamos criterios relacionados con esta disciplina por nombre
                evals = Evaluacion.objects.filter(personal=personal).order_by('-fecha')[:5]
                if evals.exists():
                    prom = round(evals.aggregate(avg=Avg('puntaje_total'))['avg'] or 0, 1)

            tareas = TareaMaterial.objects.filter(disciplina=d).order_by('-creado_en')
            tareas_data = TareaMaterialSerializer(tareas, many=True).data

            # Agrupar tareas por periodo
            periodos = {}
            for t in tareas_data:
                p = t['periodo'] or 'General'
                periodos.setdefault(p, []).append(t)

            result.append({
                'id':           d.id,
                'nombre':       d.nombre,
                'codigo':       d.codigo,
                'tipo':         d.tipo,
                'teoria_pct':   float(d.teoria_pct),
                'practica_pct': float(d.practica_pct),
                'otros_pct':    float(d.otros_pct),
                'activo':       d.activo,
                'promedio':     prom,
                'tareas':       tareas_data,
                'periodos':     periodos,
                'total_tareas': tareas.count(),
            })

        return Response({'asignaturas': result})


# ══ DETALLE DE ASIGNATURA ═════════════════════════════════════════════
class CursanteAsignaturaDetalleView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            disciplina = Disciplina.objects.get(id=pk)
        except Disciplina.DoesNotExist:
            return Response({'error': 'Disciplina no encontrada'}, status=404)

        tareas = TareaMaterial.objects.filter(disciplina=disciplina).order_by('periodo', '-creado_en')
        tareas_data = TareaMaterialSerializer(tareas, many=True).data

        periodos = {}
        for t in tareas_data:
            p = t['periodo'] or 'General'
            periodos.setdefault(p, []).append(t)

        horarios = Horario.objects.filter(disciplina=disciplina, activo=True)
        horarios_data = HorarioSerializer(horarios, many=True).data

        return Response({
            'disciplina':      DisciplinaSerializer(disciplina).data,
            'tareas':          tareas_data,
            'periodos':        periodos,
            'horarios':        horarios_data,
        })


# ══ CALENDARIO / ACTIVIDADES ══════════════════════════════════════════
class CursanteCalendarioView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actividades = Actividad.objects.select_related(
            'disciplina', 'instructor_responsable'
        ).filter(activo=True).order_by('fecha_fin')

        anuncios = Anuncio.objects.filter(
            fecha_evento__isnull=False
        ).order_by('fecha_evento')

        return Response({
            'actividades': ActividadSerializer(actividades, many=True).data,
            'anuncios':    AnuncioSerializer(anuncios, many=True).data,
        })


# ══ CALIFICACIONES ════════════════════════════════════════════════════
class CursanteCalificacionesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = get_personal(request)
        if not personal:
            return Response({'error': 'No tienes un perfil de cursante vinculado'}, status=404)

        evaluaciones = Evaluacion.objects.filter(
            personal=personal
        ).prefetch_related('detalles__criterio__categoria').order_by('-fecha')

        evals_data = []
        for ev in evaluaciones:
            nivel = ('EXCELENTE' if ev.puntaje_total >= 85 else
                     'BUENO' if ev.puntaje_total >= 70 else
                     'REGULAR' if ev.puntaje_total >= 50 else 'CRÍTICO')

            detalles = []
            for d in ev.detalles.all():
                detalles.append({
                    'criterio':  d.criterio.nombre,
                    'categoria': d.criterio.categoria.nombre,
                    'puntaje':   d.puntaje,
                })

            evals_data.append({
                'id':            ev.id,
                'fecha':         str(ev.fecha),
                'periodo':       ev.periodo,
                'puntaje_total': ev.puntaje_total,
                'nivel':         nivel,
                'observaciones': ev.observaciones,
                'detalles':      detalles,
            })

        promedio = 0
        if evals_data:
            promedio = round(sum(e['puntaje_total'] for e in evals_data) / len(evals_data), 1)

        # Promedios por categoría
        criterios = CriterioEvaluacion.objects.select_related('categoria').all()
        categorias = {}
        for cr in criterios:
            prom_cr = DetalleEvaluacion.objects.filter(
                evaluacion__personal=personal, criterio=cr
            ).aggregate(avg=Avg('puntaje'))['avg']

            cat = cr.categoria.nombre
            categorias.setdefault(cat, {'criterios': [], 'peso': cr.categoria.peso})
            categorias[cat]['criterios'].append({
                'nombre':  cr.nombre,
                'promedio': round(prom_cr, 1) if prom_cr else 0,
            })

        return Response({
            'evaluaciones':       evals_data,
            'promedio_general':   promedio,
            'total_evaluaciones': len(evals_data),
            'categorias':         categorias,
        })


# ══ HORARIOS ══════════════════════════════════════════════════════════
class CursanteHorariosView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = get_personal(request)

        qs = Horario.objects.filter(activo=True).select_related('disciplina', 'instructor')

        # Filtrar por especialidad del cursante si tiene una
        if personal and personal.especialidad:
            # Mostrar su especialidad + otros horarios generales
            qs = qs.filter(
                especialidad__in=[personal.especialidad, '']
            ) | qs.filter(especialidad='')

        horarios = qs.distinct().order_by('dia', 'hora_inicio')

        # Agrupar por día
        dias_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado']
        por_dia = {dia: [] for dia in dias_orden}

        for h in horarios:
            if h.dia in por_dia:
                por_dia[h.dia].append(HorarioSerializer(h).data)

        return Response({
            'horarios':  HorarioSerializer(horarios, many=True).data,
            'por_dia':   por_dia,
        })


# ══ PERFIL DEL CURSANTE ═══════════════════════════════════════════════
class CursantePerfilView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = get_personal(request)
        usuario  = request.user

        if not personal:
            return Response({
                'username':    usuario.username,
                'nombre':      usuario.first_name,
                'apellido':    usuario.last_name,
                'email':       usuario.email,
                'rol':         usuario.rol,
                'sin_perfil':  True,
            })

        evals = Evaluacion.objects.filter(personal=personal)
        promedio = round(evals.aggregate(avg=Avg('puntaje_total'))['avg'] or 0, 1)
        ultima   = evals.order_by('-fecha').first()

        return Response({
            'id':                  personal.id,
            'nombre':              personal.nombre,
            'apellido':            personal.apellido,
            'ci':                  personal.ci,
            'rango':               personal.rango,
            'especialidad':        personal.especialidad,
            'estado':              personal.estado,
            'fecha_ingreso':       str(personal.fecha_ingreso) if personal.fecha_ingreso else '',
            'observaciones':       personal.observaciones or '',
            'username':            usuario.username,
            'email':               usuario.email,
            'promedio_general':    promedio,
            'total_evaluaciones':  evals.count(),
            'ultima_evaluacion':   str(ultima.fecha) if ultima else None,
            'nivel': ('EXCELENTE' if promedio >= 85 else 'BUENO' if promedio >= 70
                      else 'REGULAR' if promedio >= 50 else 'CRÍTICO'),
        })