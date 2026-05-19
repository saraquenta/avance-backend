from django.db import models
from disciplinas.models import Disciplina

# ─── MODELO DE ACTIVIDADES ───────────────────────────────────────
class Actividad(models.Model):
    TIPO_CHOICES = [
        ('Entrenamiento', 'Entrenamiento'),
        ('Competencia', 'Competencia'),
        ('Seminario', 'Seminario'),
        ('Evaluación', 'Evaluación'),
        ('Demostración', 'Demostración'),
        ('Examen', 'Examen'),
    ]
    ESTADO_CHOICES = [
        ('Programada', 'Programada'),
        ('En Curso', 'En Curso'),
        ('Finalizada', 'Finalizada'),
    ]

    titulo = models.CharField(max_length=200)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    disciplina = models.ForeignKey(
        Disciplina, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='actividades'
    )
    fecha_fin = models.DateTimeField()
    ubicacion = models.CharField(max_length=200, blank=True)
    instructor_responsable = models.ForeignKey(
        'usuarios.Usuario', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='actividades_dirigidas'
    )
    estado = models.CharField(max_length=15, choices=ESTADO_CHOICES, default='Programada')
    activo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_fin']
        verbose_name = 'Actividad'
        verbose_name_plural = 'Actividades'

    def __str__(self):
        return f"{self.titulo} ({self.tipo})"


# ─── PARTICIPACIÓN EN ACTIVIDADES ───────────────────────────
class ParticipacionActividad(models.Model):
    ASISTENCIA_CHOICES = [
        ('Presente', 'Presente'),
        ('Ausente', 'Ausente'),
        ('Justificado', 'Justificado'),
    ]

    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name='participaciones')
    cursante = models.ForeignKey('personal.PersonalMilitar', on_delete=models.CASCADE)
    asistencia = models.CharField(max_length=15, choices=ASISTENCIA_CHOICES, default='Presente')
    resultado = models.CharField(max_length=100, blank=True)
    puntos_merit = models.IntegerField(default=0)
    observaciones = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['actividad', 'cursante']
        verbose_name = 'Participación'
        verbose_name_plural = 'Participaciones'

    def __str__(self):
        return f"{self.cursante} en {self.actividad}"


# ─── ANUNCIOS INSTITUCIONALES ───────────────────────────────────
class Anuncio(models.Model):
    TIPO_CHOICES = [
        ('competencia', 'Competencia'),
        ('actividad', 'Actividad'),
        ('general', 'General'),
        ('urgente', 'Urgente'),
    ]
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]

    titulo = models.CharField(max_length=200)
    contenido = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='general')
    fecha_evento = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=15, choices=ESTADO_CHOICES, default='activo')
    destacado = models.BooleanField(default=False)
    creado_por = models.ForeignKey(
        'usuarios.Usuario', 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='anuncios'
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Anuncio'
        verbose_name_plural = 'Anuncios'

    def __str__(self):
        return f"[{self.tipo.upper()}] {self.titulo}"


# ─── HORARIOS DE DISCIPLINAS ────────────────────────────────────
class Horario(models.Model):
    DIAS_CHOICES = [
        ('Lunes', 'Lunes'), 
        ('Martes', 'Martes'), 
        ('Miércoles', 'Miércoles'),
        ('Jueves', 'Jueves'), 
        ('Viernes', 'Viernes'), 
        ('Sábado', 'Sábado'),
        ('Domingo', 'Domingo'),
    ]

    disciplina = models.ForeignKey(
        Disciplina, 
        on_delete=models.CASCADE, 
        related_name='horarios'
    )
    instructor = models.ForeignKey(
        'usuarios.Usuario', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='horarios_instructor'
    )
    dia = models.CharField(max_length=15, choices=DIAS_CHOICES)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    aula = models.CharField(max_length=80, blank=True, default='Dojo Principal')
    especialidad = models.CharField(
        max_length=30, 
        blank=True,
        help_text='Filtra qué cursantes asisten (ej: KARATE)'
    )
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['dia', 'hora_inicio']
        verbose_name = 'Horario'
        verbose_name_plural = 'Horarios'

    def __str__(self):
        return f"{self.disciplina} — {self.dia} ({self.hora_inicio} - {self.hora_fin})"