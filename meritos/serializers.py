from rest_framework import serializers
from .models import Merito # Importamos el modelo local

class MeritoSerializer(serializers.ModelSerializer):
    cursante_nombre = serializers.SerializerMethodField()
    otorgado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model  = Merito  # Reemplazado None con el modelo Merito
        fields = '__all__'

    def get_cursante_nombre(self, obj):
        # Manejo de error por si el objeto cursante es nulo
        if not obj.cursante:
            return "Desconocido"
        return f"{obj.cursante.apellido} {obj.cursante.nombre} – {obj.cursante.rango.replace('_', ' ')}"

    def get_otorgado_por_nombre(self, obj):
        # Devuelve el nombre completo del usuario que otorga el mérito
        return obj.otorgado_por.get_full_name() if obj.otorgado_por else 'Sistema'

    def validate_gestion(self, value):
        import datetime
        current_year = datetime.date.today().year
        # Validación de rango de año para la gestión militar
        if not (2000 <= value <= current_year + 1):
            raise serializers.ValidationError(
                f'La gestión debe ser un año válido (4 dígitos) entre 2000 y {current_year + 1}.'
            )
        return value