# postulaciones/views.py
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import Convocatoria, Postulante, EvaluacionPostulante
from .serializers import (
    ConvocatoriaSerializer, ConvocatoriaListSerializer,
    PostulanteSerializer, EvaluacionPostulanteSerializer,
    CrearEvaluacionPostulanteSerializer, SeleccionarPostulanteSerializer,
)
from personal.models import PersonalMilitar


# ─── CONVOCATORIAS ──────────────────────────────────────────────────────────

class ConvocatoriaListCreateView(generics.ListCreateAPIView):
    queryset         = Convocatoria.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return ConvocatoriaListSerializer
        return ConvocatoriaSerializer

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user)


class ConvocatoriaDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset           = Convocatoria.objects.all()
    serializer_class   = ConvocatoriaSerializer
    permission_classes = [IsAuthenticated]


# ─── POSTULANTES ────────────────────────────────────────────────────────────

class PostulanteListCreateView(generics.ListCreateAPIView):
    serializer_class   = PostulanteSerializer
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        convocatoria_id = self.kwargs.get('convocatoria_id')
        qs = Postulante.objects.select_related(
            'evaluacion_postulante').filter(
            convocatoria_id=convocatoria_id)

        # Filtro por institución
        institucion = self.request.query_params.get('institucion')
        if institucion:
            qs = qs.filter(institucion=institucion)

        # Filtro por estado
        estado = self.request.query_params.get('estado')
        if estado:
            qs = qs.filter(estado=estado)

        return qs

    def perform_create(self, serializer):
        convocatoria = get_object_or_404(
            Convocatoria, pk=self.kwargs['convocatoria_id'])
        serializer.save(convocatoria=convocatoria)


class PostulanteDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset           = Postulante.objects.all()
    serializer_class   = PostulanteSerializer
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser, JSONParser]


# ─── EVALUACIÓN DE POSTULANTE ───────────────────────────────────────────────

class EvaluarPostulanteView(APIView):
    """
    POST /api/postulaciones/evaluar/
    Recibe puntajes, calcula ponderado, corre clasificación ML
    y actualiza el estado del postulante.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = CrearEvaluacionPostulanteSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        data = ser.validated_data
        postulante = get_object_or_404(Postulante, pk=data['postulante_id'])

        with transaction.atomic():
            # Crear o actualizar evaluación
            eval_obj, _ = EvaluacionPostulante.objects.get_or_create(
                postulante=postulante,
                defaults={'evaluador': request.user}
            )
            eval_obj.evaluador     = request.user
            eval_obj.resistencia   = data['resistencia']
            eval_obj.fuerza        = data['fuerza']
            eval_obj.velocidad     = data['velocidad']
            eval_obj.tecnica_basica = data['tecnica_basica']
            eval_obj.coordinacion  = data['coordinacion']
            eval_obj.precision     = data['precision']
            eval_obj.disciplina    = data['disciplina']
            eval_obj.actitud       = data['actitud']
            eval_obj.trabajo_equipo = data['trabajo_equipo']
            eval_obj.observaciones = data.get('observaciones', '')

            # Cálculo ponderado + clasificación ML
            eval_obj.calcular_puntajes()
            eval_obj.save()

            # Actualizar estado del postulante
            postulante.estado = eval_obj.clasificacion_ml
            postulante.save()

        return Response(
            EvaluacionPostulanteSerializer(eval_obj).data,
            status=status.HTTP_200_OK
        )


# ─── SELECCIÓN FINAL ────────────────────────────────────────────────────────

class SeleccionarPostulantesView(APIView):
    """
    POST /api/postulaciones/seleccionar/
    Confirma la selección: marca postulantes como SELECCIONADO
    y crea el PersonalMilitar correspondiente en la EAME.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = SeleccionarPostulanteSerializer(data=request.data)
        if not ser.is_valid():
            return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

        ids             = ser.validated_data['postulante_ids']
        fecha_ingreso   = ser.validated_data['fecha_ingreso_eame']
        postulantes     = Postulante.objects.filter(
            pk__in=ids, estado__in=['APTO', 'CONDICIONAL'])

        if not postulantes.exists():
            return Response(
                {'error': 'No se encontraron postulantes APTOS o CONDICIONALES con esos IDs.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        creados = []
        with transaction.atomic():
            for p in postulantes:
                if p.personal_creado:
                    continue  # Ya fue seleccionado antes

                # Crear PersonalMilitar en la EAME
                personal = PersonalMilitar.objects.create(
                    nombre        = p.nombre,
                    apellido      = p.apellido,
                    ci            = p.ci,
                    rango         = p.rango,
                    especialidad  = p.especialidad,
                    estado        = 'ACTIVO',
                    fecha_ingreso = fecha_ingreso,
                    observaciones = (
                        f"Ingresó por convocatoria: {p.convocatoria.titulo}. "
                        f"Institución de origen: {p.get_institucion_display()}. "
                        f"Puntaje de selección: "
                        f"{p.evaluacion_postulante.puntaje_total:.1f}"
                        if hasattr(p, 'evaluacion_postulante') else
                        f"Ingresó por convocatoria: {p.convocatoria.titulo}"
                    ),
                )
                p.personal_creado = personal
                p.estado          = 'SELECCIONADO'
                p.save()
                creados.append({
                    'postulante_id': p.id,
                    'nombre'       : str(p),
                    'personal_id'  : personal.id,
                })

        return Response({
            'seleccionados': creados,
            'total'        : len(creados),
            'mensaje'      : f'{len(creados)} postulante(s) ingresaron como personal activo de la EAME.',
        }, status=status.HTTP_200_OK)


# ─── ESTADÍSTICAS PARA LA VISUALIZACIÓN 3D ──────────────────────────────────

class EstadisticasConvocatoriaView(APIView):
    """
    GET /api/postulaciones/<convocatoria_id>/estadisticas/
    Retorna datos listos para la visualización 3D de Arena.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, convocatoria_id):
        convocatoria = get_object_or_404(Convocatoria, pk=convocatoria_id)
        postulantes  = Postulante.objects.filter(
            convocatoria=convocatoria).select_related('evaluacion_postulante')

        # Datos por institución
        instituciones = {}
        for p in postulantes:
            inst = p.institucion
            if inst not in instituciones:
                instituciones[inst] = {
                    'nombre' : p.get_institucion_display(),
                    'codigo' : inst,
                    'total'  : 0,
                    'aptos'  : 0,
                    'promedio': 0,
                    'postulantes': [],
                }
            ev = getattr(p, 'evaluacion_postulante', None)
            puntaje = ev.puntaje_total if ev else 0
            instituciones[inst]['total'] += 1
            instituciones[inst]['postulantes'].append({
                'id'           : p.id,
                'nombre'       : str(p),
                'institucion'  : inst,
                'estado'       : p.estado,
                'puntaje_total': puntaje,
                'puntaje_fisico' : ev.puntaje_fisico  if ev else 0,
                'puntaje_tecnico': ev.puntaje_tecnico if ev else 0,
                'puntaje_actitud': ev.puntaje_actitud if ev else 0,
                'clasificacion': ev.clasificacion_ml  if ev else 'PENDIENTE',
                'confianza'    : ev.confianza_ml      if ev else 0,
            })
            if p.estado in ('APTO', 'SELECCIONADO'):
                instituciones[inst]['aptos'] += 1

        # Calcular promedios
        for inst_data in instituciones.values():
            pts = [x['puntaje_total']
                   for x in inst_data['postulantes'] if x['puntaje_total'] > 0]
            inst_data['promedio'] = sum(pts) / len(pts) if pts else 0

        return Response({
            'convocatoria': {
                'id'           : convocatoria.id,
                'titulo'       : convocatoria.titulo,
                'puntaje_minimo': convocatoria.puntaje_minimo,
                'cupo_maximo'  : convocatoria.cupo_maximo,
            },
            'instituciones'   : list(instituciones.values()),
            'total_postulantes': postulantes.count(),
            'total_aptos'     : postulantes.filter(
                estado__in=['APTO', 'SELECCIONADO']).count(),
        })
