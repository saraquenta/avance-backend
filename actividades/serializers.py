from rest_framework import serializers
from .models import Actividad, ParticipacionActividad, Anuncio, Horario
from disciplinas.serializers import DisciplinaSerializer

# ─── SERIALIZADOR DE PARTICIPACIÓN ───────────────────────────────
class ParticipacionActividadSerializer(serializers.ModelSerializer):
    cursante_nombre = serializers.ReadOnlyField(source='cursante.nombre_completo') # Ajustar según tu modelo PersonalMilitar

    class Meta:
        model = ParticipacionActividad
        fields = '__all__'

# ─── SERIALIZADOR DE ACTIVIDAD ───────────────────────────────────
class ActividadSerializer(serializers.ModelSerializer):
    # Opcional: para ver detalles de la disciplina en lugar de solo el ID
    # disciplina_detalle = DisciplinaSerializer(source='disciplina', read_only=True)
    participantes_count = serializers.IntegerField(source='participaciones.count', read_only=True)

    class Meta:
        model = Actividad
        fields = '__all__'

# ─── SERIALIZADOR DE ANUNCIO ─────────────────────────────────────
class AnuncioSerializer(serializers.ModelSerializer):
    creado_por_nombre = serializers.ReadOnlyField(source='creado_por.username')

    class Meta:
        model = Anuncio
        fields = '__all__'

# ─── SERIALIZADOR DE HORARIO ─────────────────────────────────────
class HorarioSerializer(serializers.ModelSerializer):
    disciplina_nombre = serializers.ReadOnlyField(source='disciplina.nombre')
    instructor_nombre = serializers.ReadOnlyField(source='instructor.username')

    class Meta:
        model = Horario
        fields = '__all__'