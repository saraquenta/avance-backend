from rest_framework import serializers
from .models import PersonalMilitar

class PersonalSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = PersonalMilitar
        fields = '__all__'

    def get_nombre_completo(self, obj):
        return f"{obj.rango} {obj.apellido} {obj.nombre}"