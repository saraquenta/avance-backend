# disciplinas/serializers.py
from rest_framework import serializers
from .models import Disciplina, TareaMaterial


class DisciplinaSerializer(serializers.ModelSerializer):
    total_pct = serializers.ReadOnlyField()

    class Meta:
        model  = Disciplina
        fields = '__all__'

    def validate(self, data):
        total = (
            float(data.get('teoria_pct', 0)) +
            float(data.get('practica_pct', 0)) +
            float(data.get('otros_pct', 0))
        )
        if abs(total - 100) > 0.01:
            raise serializers.ValidationError(
                f'Los porcentajes deben sumar exactamente 100%. Suma actual: {total}%'
            )
        return data


class TareaMaterialSerializer(serializers.ModelSerializer):
    disciplina_nombre  = serializers.CharField(source='disciplina.nombre', read_only=True)
    creado_por_nombre  = serializers.SerializerMethodField()

    class Meta:
        model  = TareaMaterial
        fields = '__all__'

    def get_creado_por_nombre(self, obj):
        return obj.creado_por.get_full_name() if obj.creado_por else 'Instructor'