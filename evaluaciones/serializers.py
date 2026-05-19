# backend/evaluaciones/serializers.py — REEMPLAZAR COMPLETO
import json
from rest_framework import serializers
from .models import CategoriaEvaluacion, CriterioEvaluacion, Evaluacion, DetalleEvaluacion


class CriterioSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    class Meta:
        model  = CriterioEvaluacion
        fields = '__all__'


class CategoriaSerializer(serializers.ModelSerializer):
    criterios = CriterioSerializer(many=True, read_only=True)
    class Meta:
        model  = CategoriaEvaluacion
        fields = '__all__'


class DetalleSerializer(serializers.ModelSerializer):
    criterio_nombre  = serializers.CharField(source='criterio.nombre',           read_only=True)
    categoria_nombre = serializers.CharField(source='criterio.categoria.nombre',  read_only=True)
    class Meta:
        model  = DetalleEvaluacion
        fields = '__all__'


class EvaluacionSerializer(serializers.ModelSerializer):
    detalles          = DetalleSerializer(many=True, read_only=True)
    personal_nombre   = serializers.CharField(source='personal.__str__',          read_only=True)
    evaluador_nombre  = serializers.CharField(source='evaluador.get_full_name',   read_only=True)
    disciplina_nombre = serializers.CharField(source='disciplina.nombre',          read_only=True)
    nivel             = serializers.SerializerMethodField()
    # ── CORRECCIÓN: sin source= cuando el nombre del campo == nombre de la propiedad
    video_url         = serializers.SerializerMethodField()
    tiene_video       = serializers.SerializerMethodField()

    class Meta:
        model  = Evaluacion
        fields = '__all__'

    def get_nivel(self, obj):
        p = obj.puntaje_total
        if p >= 85: return 'EXCELENTE'
        if p >= 70: return 'BUENO'
        if p >= 50: return 'REGULAR'
        return 'CRITICO'

    def get_video_url(self, obj):
        """Retorna la URL del video (archivo subido o URL externa)."""
        if obj.video_archivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.video_archivo.url)
            return obj.video_archivo.url
        return obj.video_prueba or ''

    def get_tiene_video(self, obj):
        return bool(obj.video_archivo or obj.video_prueba)


class RadarCompetenciasSerializer(serializers.ModelSerializer):
    nombre    = serializers.CharField(source='criterio.nombre',           read_only=True)
    categoria = serializers.CharField(source='criterio.categoria.nombre', read_only=True)
    class Meta:
        model  = DetalleEvaluacion
        fields = ['nombre', 'puntaje', 'categoria']


class CrearEvaluacionSerializer(serializers.Serializer):
    personal_id   = serializers.IntegerField()
    periodo       = serializers.CharField()
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')
    puntajes      = serializers.DictField(child=serializers.FloatField(), required=False, default=dict)
    disciplina_id = serializers.IntegerField(required=False, allow_null=True)
    video_prueba  = serializers.URLField(required=False, allow_blank=True, default='')

    def validate_puntajes(self, value):
        if isinstance(value, str):
            try:
                return json.loads(value)
            except Exception:
                raise serializers.ValidationError('puntajes debe ser un dict o JSON válido')
        return value

    def create(self, validated_data):
        from personal.models import PersonalMilitar
        request = self.context['request']

        personal  = PersonalMilitar.objects.get(id=validated_data['personal_id'])
        criterios = CriterioEvaluacion.objects.select_related('categoria').all()

        # Calcular puntaje ponderado
        puntaje_total = 0.0
        puntajes = validated_data.get('puntajes') or {}
        cats = {}
        for cr in criterios:
            cats.setdefault(cr.categoria_id, {'criterios': [], 'peso': cr.categoria.peso})
            cats[cr.categoria_id]['criterios'].append(cr)
        for cat_data in cats.values():
            n = len(cat_data['criterios'])
            if n == 0: continue
            pw = cat_data['peso'] / n
            for cr in cat_data['criterios']:
                puntaje_total += float(puntajes.get(str(cr.id), 0)) * (pw / 100)

        evaluacion = Evaluacion.objects.create(
            personal      = personal,
            evaluador     = request.user,
            periodo       = validated_data['periodo'],
            observaciones = validated_data.get('observaciones', ''),
            puntaje_total = round(puntaje_total, 2),
            video_prueba  = validated_data.get('video_prueba', ''),
        )

        # Disciplina
        disc_id = validated_data.get('disciplina_id')
        if disc_id:
            try:
                from disciplinas.models import Disciplina
                evaluacion.disciplina = Disciplina.objects.get(id=disc_id)
            except Exception:
                pass

        # Archivo de video (multipart)
        if 'video_archivo' in request.FILES:
            evaluacion.video_archivo = request.FILES['video_archivo']

        evaluacion.save()

        # Crear detalles por criterio
        for cr in criterios:
            DetalleEvaluacion.objects.create(
                evaluacion=evaluacion,
                criterio=cr,
                puntaje=float(puntajes.get(str(cr.id), 0)),
            )

        return evaluacion