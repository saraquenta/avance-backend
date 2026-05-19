# postulaciones/admin.py
from django.contrib import admin
from .models import Convocatoria, Postulante, EvaluacionPostulante

@admin.register(Convocatoria)
class ConvocatoriaAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'estado', 'cupo_maximo',
                    'fecha_apertura', 'fecha_cierre']
    list_filter  = ['estado']

@admin.register(Postulante)
class PostulanteAdmin(admin.ModelAdmin):
    list_display = ['nombre_completo', 'institucion', 'rango', 'estado', 'convocatoria']
    list_filter  = ['institucion', 'estado', 'convocatoria']
    search_fields = ['nombre', 'apellido', 'ci']

@admin.register(EvaluacionPostulante)
class EvaluacionPostulanteAdmin(admin.ModelAdmin):
    list_display = ['postulante', 'puntaje_total', 'clasificacion_ml', 'confianza_ml']
    list_filter  = ['clasificacion_ml']
from django.contrib import admin

# Register your models here.
