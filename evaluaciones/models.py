# backend/evaluaciones/models.py — REEMPLAZAR COMPLETO
from django.db import models
from personal.models import PersonalMilitar
from usuarios.models import Usuario


class CategoriaEvaluacion(models.Model):
    nombre = models.CharField(max_length=100)
    peso   = models.FloatField(help_text='Peso en porcentaje, ej: 40.0')
    def __str__(self): return f'{self.nombre} ({self.peso}%)'


class CriterioEvaluacion(models.Model):
    categoria   = models.ForeignKey(CategoriaEvaluacion, on_delete=models.CASCADE, related_name='criterios')
    nombre      = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    def __str__(self): return f'{self.categoria.nombre} - {self.nombre}'


class Evaluacion(models.Model):
    personal      = models.ForeignKey(PersonalMilitar, on_delete=models.CASCADE, related_name='evaluaciones')
    evaluador     = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True)
    fecha         = models.DateField(auto_now_add=True)
    periodo       = models.CharField(max_length=50)
    puntaje_total = models.FloatField(default=0)
    observaciones = models.TextField(blank=True)

    # ── Módulo Docente ────────────────────────────────────────────────────
    disciplina = models.ForeignKey(
        'disciplinas.Disciplina',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='evaluaciones',
    )
    # Video de evidencia: archivo subido por el docente
    video_archivo = models.FileField(
        upload_to='evaluaciones/videos/',
        null=True, blank=True,
        help_text='Archivo de video de evidencia subido por el docente',
    )
    # URL alternativa (YouTube, Drive, etc.)
    video_prueba = models.URLField(
        blank=True, default='',
        help_text='URL alternativa del video de evidencia',
    )

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.personal} - {self.fecha} - {self.puntaje_total}'

    @property
    def tiene_video(self):
        return bool(self.video_archivo or self.video_prueba)

    @property
    def video_url(self):
        """Devuelve la URL del video (archivo o URL externa)."""
        if self.video_archivo:
            return self.video_archivo.url
        return self.video_prueba or ''


class DetalleEvaluacion(models.Model):
    evaluacion = models.ForeignKey(Evaluacion, on_delete=models.CASCADE, related_name='detalles')
    criterio   = models.ForeignKey(CriterioEvaluacion, on_delete=models.CASCADE)
    puntaje    = models.FloatField()
    def __str__(self): return f'{self.criterio.nombre}: {self.puntaje}'