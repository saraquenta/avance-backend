from rest_framework import serializers  # <--- ESTA ES LA IMPORTACIÓN QUE FALTA
from .models import Baja               # Importamos el modelo local

class BajaSerializer(serializers.ModelSerializer):
    cursante_nombre = serializers.SerializerMethodField()
    aprobado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model  = Baja  # Reemplazado None por el modelo Baja
        fields = '__all__'

    def get_cursante_nombre(self, obj):
        p = obj.cursante
        # Manejamos el caso de que el objeto personal sea nulo por seguridad
        if not p:
            return "Desconocido"
        return f"{p.apellido} {p.nombre} – {p.rango.replace('_', ' ')} – CI: {p.ci}"

    def get_aprobado_por_nombre(self, obj):
        return obj.aprobado_por.get_full_name() if obj.aprobado_por else None