from rest_framework import serializers
from .models import Competencia, ParticipanteCompetencia, ResultadoCompetencia


class ResultadoSerializer(serializers.ModelSerializer):
    video_url = serializers.SerializerMethodField()
    class Meta:
        model  = ResultadoCompetencia
        fields = '__all__'
    def get_video_url(self, obj):
        if obj.video_actuacion:
            req = self.context.get('request')
            if req: return req.build_absolute_uri(obj.video_actuacion.url)
            return obj.video_actuacion.url
        return ''


class ParticipanteSerializer(serializers.ModelSerializer):
    nombre    = serializers.CharField(source='personal.__str__', read_only=True)
    resultado = ResultadoSerializer(read_only=True)
    class Meta:
        model  = ParticipanteCompetencia
        fields = '__all__'


class CompetenciaSerializer(serializers.ModelSerializer):
    participantes_count = serializers.SerializerMethodField()
    class Meta:
        model  = Competencia
        fields = '__all__'
    def get_participantes_count(self, obj):
        return obj.participantes.filter(confirmado=True).count()