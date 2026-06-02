# backend/evaluaciones/serializers.py  ← reemplazar completo
import json
import logging

from rest_framework import serializers
from .models import CategoriaEvaluacion, CriterioEvaluacion, Evaluacion, DetalleEvaluacion

logger = logging.getLogger(__name__)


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
    personal_nombre   = serializers.CharField(source='personal.__str__',        read_only=True)
    evaluador_nombre  = serializers.CharField(source='evaluador.get_full_name', read_only=True)
    disciplina_nombre = serializers.CharField(source='disciplina.nombre',        read_only=True)
    nivel             = serializers.SerializerMethodField()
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

    # ── CLAVE DEL FIX: CharField en lugar de DictField ──────────────────────
    # El frontend envía puntajes como FormData multipart → llega como STRING JSON.
    # DictField(child=FloatField()) intenta deserializarlo antes de validate_puntajes
    # y devuelve {} vacío porque recibe un string. CharField lo acepta sin transformar.
    puntajes      = serializers.CharField(required=False, allow_blank=True, default='{}')

    disciplina_id = serializers.IntegerField(required=False, allow_null=True)
    video_prueba  = serializers.URLField(required=False, allow_blank=True, default='')

    def _parsear_puntajes(self, raw) -> dict:
        """
        Convierte el valor crudo de puntajes a dict {str: float}.
        Acepta: string JSON, dict nativo, o vacío.
        """
        if not raw:
            return {}

        # Si ya es dict (ej: cuando llega como JSON body, no FormData)
        if isinstance(raw, dict):
            return {str(k): float(v) for k, v in raw.items()}

        # Si es string → parsear
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw or raw in ('{}', ''):
                return {}
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return {str(k): float(v) for k, v in parsed.items()}
            except (json.JSONDecodeError, ValueError, TypeError) as e:
                logger.error(f"[SERIALIZER] Error parseando puntajes: {e} | raw={raw[:200]}")
                return {}

        return {}

    def _calcular_puntaje_total(self, puntajes: dict, categorias_qs) -> float:
        """
        Fórmula: Σ ( promedio_criterios_de_categoría × peso_categoría / 100 )

        Si los pesos suman 0, distribuye equitativamente entre categorías.
        Si los pesos no suman 100, normaliza proporcionalmente.
        """
        if not categorias_qs:
            return 0.0

        # Agrupar criterios por categoría
        cat_data = {}
        for cat in categorias_qs:
            crs = list(cat.criterios.all())
            cat_data[cat.id] = {
                'nombre':    cat.nombre,
                'peso':      float(cat.peso or 0),
                'criterios': [cr.id for cr in crs],
            }

        # Calcular promedio por categoría
        promedios = {}
        for cat_id, datos in cat_data.items():
            ids = datos['criterios']
            n   = len(ids)
            if n == 0:
                promedios[cat_id] = {'promedio': 0.0, 'peso': datos['peso']}
                continue
            suma = sum(float(puntajes.get(str(cid), 0)) for cid in ids)
            promedios[cat_id] = {
                'promedio': suma / n,
                'peso':     datos['peso'],
            }

        # Determinar peso efectivo
        peso_total_bd = sum(v['peso'] for v in promedios.values())

        if peso_total_bd < 1.0:
            # Pesos son 0 → distribuir equitativamente
            n_cats = len(promedios)
            peso_efectivo_por_cat = 100.0 / n_cats if n_cats > 0 else 0.0
            puntaje_total = sum(
                v['promedio'] * (peso_efectivo_por_cat / 100.0)
                for v in promedios.values()
            )
            logger.warning(
                f"[CALC] Pesos BD=0, usando distribución equitativa ({peso_efectivo_por_cat:.2f}% c/u)"
            )
        else:
            # Normalizar para que sumen exactamente 100
            puntaje_total = sum(
                v['promedio'] * (v['peso'] / peso_total_bd)
                for v in promedios.values()
            )

        result = round(puntaje_total, 2)

        # Log detallado para verificación
        logger.info(f"[CALC] Resultado: {result}")
        for cat_id, v in promedios.items():
            logger.info(
                f"  Cat {cat_data[cat_id]['nombre']}: "
                f"promedio={v['promedio']:.2f}, peso={v['peso']}%"
            )

        return result

    def create(self, validated_data):
        from personal.models import PersonalMilitar
        request = self.context['request']

        # ── Parsear puntajes ─────────────────────────────────────────────────
        puntajes_raw = validated_data.get('puntajes', '{}')
        puntajes     = self._parsear_puntajes(puntajes_raw)

        print(f"\n[SERIALIZER] puntajes_raw tipo={type(puntajes_raw).__name__} valor={str(puntajes_raw)[:100]}")
        print(f"[SERIALIZER] puntajes parseados: {puntajes}")

        # ── Personal ─────────────────────────────────────────────────────────
        personal_id = validated_data['personal_id']
        try:
            personal = PersonalMilitar.objects.get(id=personal_id)
        except PersonalMilitar.DoesNotExist:
            raise serializers.ValidationError({'personal_id': 'Personal no encontrado.'})

        # ── Categorías y criterios (una query con prefetch) ──────────────────
        categorias_qs = list(
            CategoriaEvaluacion.objects.prefetch_related('criterios').all()
        )

        # ── Calcular puntaje total ───────────────────────────────────────────
        puntaje_total = self._calcular_puntaje_total(puntajes, categorias_qs)
        print(f"[SERIALIZER] puntaje_total calculado: {puntaje_total}")

        # ── Crear evaluación ─────────────────────────────────────────────────
        evaluacion = Evaluacion.objects.create(
            personal      = personal,
            evaluador     = request.user,
            periodo       = validated_data['periodo'],
            observaciones = validated_data.get('observaciones', ''),
            puntaje_total = puntaje_total,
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

        # Video
        if 'video_archivo' in request.FILES:
            evaluacion.video_archivo = request.FILES['video_archivo']

        evaluacion.save()

        # ── Guardar detalles por criterio ────────────────────────────────────
        todos_criterios = CriterioEvaluacion.objects.all()
        detalles = [
            DetalleEvaluacion(
                evaluacion = evaluacion,
                criterio   = cr,
                puntaje    = float(puntajes.get(str(cr.id), 0)),
            )
            for cr in todos_criterios
        ]
        DetalleEvaluacion.objects.bulk_create(detalles)

        print(f"[SERIALIZER] Evaluacion {evaluacion.id} guardada. puntaje_total en BD: {evaluacion.puntaje_total}")
        print(f"[SERIALIZER] Detalles guardados: {len(detalles)}")

        return evaluacion