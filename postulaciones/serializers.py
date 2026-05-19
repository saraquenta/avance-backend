# postulaciones/serializers.py
from rest_framework import serializers
from .models import Convocatoria, Postulante, EvaluacionPostulante


class EvaluacionPostulanteSerializer(serializers.ModelSerializer):
    evaluador_nombre = serializers.CharField(
        source='evaluador.get_full_name', read_only=True)

    class Meta:
        model  = EvaluacionPostulante
        fields = '__all__'
        read_only_fields = [
            'puntaje_fisico', 'puntaje_tecnico', 'puntaje_actitud',
            'puntaje_total', 'clasificacion_ml', 'confianza_ml',
            'evaluador', 'fecha',
        ]


class PostulanteSerializer(serializers.ModelSerializer):
    evaluacion_postulante = EvaluacionPostulanteSerializer(read_only=True)
    nombre_completo       = serializers.SerializerMethodField()
    institucion_display   = serializers.CharField(
        source='get_institucion_display', read_only=True)
    estado_display        = serializers.CharField(
        source='get_estado_display', read_only=True)
    tiene_evaluacion      = serializers.BooleanField(read_only=True)

    class Meta:
        model  = Postulante
        fields = '__all__'

    def get_nombre_completo(self, obj):
        return f"{obj.rango} {obj.apellido} {obj.nombre}"


class ConvocatoriaSerializer(serializers.ModelSerializer):
    total_postulantes = serializers.IntegerField(read_only=True)
    total_aptos       = serializers.IntegerField(read_only=True)
    postulantes       = PostulanteSerializer(many=True, read_only=True)
    estado_display    = serializers.CharField(
        source='get_estado_display', read_only=True)

    class Meta:
        model  = Convocatoria
        fields = '__all__'
        read_only_fields = ['creado_por', 'creado_en']


class ConvocatoriaListSerializer(serializers.ModelSerializer):
    """Versión liviana sin postulantes para listados."""
    total_postulantes = serializers.IntegerField(read_only=True)
    total_aptos       = serializers.IntegerField(read_only=True)
    estado_display    = serializers.CharField(
        source='get_estado_display', read_only=True)

    class Meta:
        model  = Convocatoria
        fields = [
            'id', 'titulo', 'descripcion', 'cupo_maximo',
            'fecha_apertura', 'fecha_cierre', 'puntaje_minimo',
            'estado', 'estado_display', 'total_postulantes',
            'total_aptos', 'creado_en',
        ]


class CrearEvaluacionPostulanteSerializer(serializers.Serializer):
    """Serializer para crear/actualizar una evaluación de postulante."""
    postulante_id  = serializers.IntegerField()
    # Categoría Físico
    resistencia    = serializers.FloatField(min_value=0, max_value=100)
    fuerza         = serializers.FloatField(min_value=0, max_value=100)
    velocidad      = serializers.FloatField(min_value=0, max_value=100)
    # Categoría Técnico
    tecnica_basica = serializers.FloatField(min_value=0, max_value=100)
    coordinacion   = serializers.FloatField(min_value=0, max_value=100)
    precision      = serializers.FloatField(min_value=0, max_value=100)
    # Categoría Actitud
    disciplina     = serializers.FloatField(min_value=0, max_value=100)
    actitud        = serializers.FloatField(min_value=0, max_value=100)
    trabajo_equipo = serializers.FloatField(min_value=0, max_value=100)
    observaciones  = serializers.CharField(required=False, allow_blank=True)


class SeleccionarPostulanteSerializer(serializers.Serializer):
    """Serializer para confirmar selección y crear personal EAME."""
    postulante_ids     = serializers.ListField(
        child=serializers.IntegerField(), min_length=1)
    fecha_ingreso_eame = serializers.DateField()
