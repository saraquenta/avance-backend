from rest_framework import serializers
from .models import Disciplina, TareaMaterial


class DocenteSimpleSerializer(serializers.Serializer):
    id             = serializers.IntegerField()
    username       = serializers.CharField()
    nombre_completo = serializers.SerializerMethodField()
    rol            = serializers.CharField()

    def get_nombre_completo(self, obj):
        nombre = f"{obj.first_name} {obj.last_name}".strip()
        return nombre or obj.username


class DisciplinaSerializer(serializers.ModelSerializer):
    docente_info       = serializers.SerializerMethodField()
    tipo_display       = serializers.CharField(source="get_tipo_display", read_only=True)
    creado_por_nombre  = serializers.SerializerMethodField()
    total_evaluaciones = serializers.SerializerMethodField()

    class Meta:
        model  = Disciplina
        fields = "__all__"
        read_only_fields = ["creado_por", "creado_en", "modificado_en"]

    def get_docente_info(self, obj):
        if not obj.docente_asignado:
            return None
        u = obj.docente_asignado
        return {
            "id":              u.id,
            "username":        u.username,
            "nombre_completo": f"{u.first_name} {u.last_name}".strip() or u.username,
            "rol":             getattr(u, "rol", ""),
        }

    def get_creado_por_nombre(self, obj):
        if obj.creado_por:
            return f"{obj.creado_por.first_name} {obj.creado_por.last_name}".strip() or obj.creado_por.username
        return ""

    def get_total_evaluaciones(self, obj):
        try:
            return obj.evaluaciones.count()
        except Exception:
            return 0


class TareaMaterialSerializer(serializers.ModelSerializer):
    disciplina_nombre = serializers.CharField(source="disciplina.nombre", read_only=True)
    tipo_display      = serializers.CharField(source="get_tipo_display", read_only=True)
    creado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model  = TareaMaterial
        fields = "__all__"
        read_only_fields = ["creado_por", "creado_en"]

    def get_creado_por_nombre(self, obj):
        if obj.creado_por:
            return f"{obj.creado_por.first_name} {obj.creado_por.last_name}".strip() or obj.creado_por.username
        return ""