from django.db import models
from personal.models import PersonalMilitar
from usuarios.models import Usuario


class Competencia(models.Model):
    TIPOS = [
        ('INTERNA',        'Interna'),
        ('NACIONAL',       'Nacional'),
        ('INTERNACIONAL',  'Internacional'),
    ]
    ESTADOS = [
        ('ABIERTA',               'Abierta'),
        ('EN_CURSO',              'En Curso'),
        ('PENDIENTE_APROBACION',  'Pendiente Aprobación'),   # ← NUEVO
        ('FINALIZADA',            'Finalizada'),
    ]

    nombre      = models.CharField(max_length=200)
    tipo        = models.CharField(max_length=20, choices=TIPOS)
    fecha       = models.DateField()
    sede        = models.CharField(max_length=200)
    disciplinas = models.ManyToManyField('disciplinas.Disciplina', blank=True)
    cupo        = models.IntegerField(default=10)
    descripcion = models.TextField(blank=True)
    estado      = models.CharField(
        max_length=25,          # ← era 20, cambiado a 25 por seguridad
        choices=ESTADOS,
        default='ABIERTA',
    )
    creado_por  = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL, null=True,
        related_name='competencias_creadas',
    )
    creado_en   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']

    def __str__(self):
        return f'{self.nombre} ({self.tipo})'


class ParticipanteCompetencia(models.Model):
    competencia        = models.ForeignKey(Competencia, on_delete=models.CASCADE, related_name='participantes')
    personal           = models.ForeignKey(PersonalMilitar, on_delete=models.CASCADE, related_name='competencias')
    similitud_ml       = models.FloatField(default=0, help_text='Score cosine similarity 0-100')
    confirmado         = models.BooleanField(default=False)
    clasificado        = models.BooleanField(default=False)
    notificado         = models.BooleanField(default=False)
    fecha_confirmacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [('competencia', 'personal')]

    def __str__(self):
        return f'{self.personal} → {self.competencia}'


class ResultadoCompetencia(models.Model):
    participante         = models.OneToOneField(
        ParticipanteCompetencia, on_delete=models.CASCADE,
        related_name='resultado',
    )
    posicion             = models.IntegerField(null=True, blank=True)
    puntaje_jueces       = models.FloatField(null=True, blank=True)
    notas                = models.TextField(blank=True)
    video_actuacion      = models.FileField(
        upload_to='competencias/videos/', null=True, blank=True,
    )
    fotos                = models.TextField(blank=True, default='')
    marcadores           = models.JSONField(default=list, blank=True)
    certificado_otorgado = models.BooleanField(default=False)
    registrado_por       = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True)
    registrado_en        = models.DateTimeField(auto_now_add=True)

    # ── Campos nuevos (requieren migración) ──────────────────────────────
    video_url_texto  = models.TextField(blank=True, default='',
                           verbose_name='URL del video (Drive/YouTube)')
    fotos_evidencia  = models.JSONField(blank=True, default=list,
                           verbose_name='Fotos de evidencia (URLs)')

    def __str__(self):
        return f'Resultado {self.participante}'