# postulaciones/models.py
from django.db import models
from usuarios.models import Usuario
from personal.models import PersonalMilitar


class Convocatoria(models.Model):
    ESTADO_CHOICES = [
        ('BORRADOR',  'Borrador'),
        ('ACTIVA',    'Activa'),
        ('CERRADA',   'Cerrada'),
        ('FINALIZADA','Finalizada'),
    ]

    titulo          = models.CharField(max_length=200)
    descripcion     = models.TextField(blank=True)
    cupo_maximo     = models.PositiveIntegerField(default=20)
    fecha_apertura  = models.DateField()
    fecha_cierre    = models.DateField()
    puntaje_minimo  = models.FloatField(default=60.0,
        help_text="Puntaje mínimo para ser considerado APTO")
    estado          = models.CharField(max_length=20,
        choices=ESTADO_CHOICES, default='BORRADOR')
    creado_por      = models.ForeignKey(Usuario,
        on_delete=models.SET_NULL, null=True, related_name='convocatorias')
    creado_en       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        verbose_name        = 'Convocatoria'
        verbose_name_plural = 'Convocatorias'

    def __str__(self):
        return self.titulo

    @property
    def total_postulantes(self):
        return self.postulantes.count()

    @property
    def total_aptos(self):
        return self.postulantes.filter(
            estado__in=['APTO', 'SELECCIONADO']).count()


class Postulante(models.Model):
    INSTITUCION_CHOICES = [
        ('EJERCITO',     'Ejército de Bolivia'),
        ('FUERZA_AEREA', 'Fuerza Aérea Boliviana'),
        ('FUERZA_NAVAL', 'Fuerza Naval Boliviana'),
        ('POLICIA',      'Policía Boliviana'),
    ]
    ESTADO_CHOICES = [
        ('PENDIENTE',    'Pendiente de Evaluación'),
        ('EVALUADO',     'Evaluado'),
        ('APTO',         'Apto'),
        ('CONDICIONAL',  'Condicional'),
        ('NO_APTO',      'No Apto'),
        ('SELECCIONADO', 'Seleccionado - Ingresó EAME'),
    ]
    RANGO_CHOICES = PersonalMilitar.RANGO_CHOICES
    ESPECIALIDAD_CHOICES = PersonalMilitar.ESPECIALIDAD_CHOICES

    convocatoria    = models.ForeignKey(Convocatoria,
        on_delete=models.CASCADE, related_name='postulantes')
    nombre          = models.CharField(max_length=100)
    apellido        = models.CharField(max_length=100)
    ci              = models.CharField(max_length=20)
    rango           = models.CharField(max_length=30, choices=RANGO_CHOICES)
    institucion     = models.CharField(max_length=20,
        choices=INSTITUCION_CHOICES, default='EJERCITO')
    especialidad    = models.CharField(max_length=30,
        choices=ESPECIALIDAD_CHOICES, default='KARATE')
    estado          = models.CharField(max_length=20,
        choices=ESTADO_CHOICES, default='PENDIENTE')
    observaciones   = models.TextField(blank=True)
    video_url       = models.URLField(blank=True,
        help_text="URL del video de evaluación física (YouTube, Drive, etc.)")
    video_archivo   = models.FileField(
        upload_to='postulaciones/videos/', blank=True, null=True,
        help_text="Archivo de video subido directamente")
    personal_creado = models.OneToOneField(PersonalMilitar,
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='postulacion_origen',
        help_text="Personal EAME creado al seleccionar al postulante")
    fecha_postulacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_postulacion']
        verbose_name        = 'Postulante'
        verbose_name_plural = 'Postulantes'
        unique_together     = [['convocatoria', 'ci']]

    def __str__(self):
        return f"{self.rango} {self.apellido} {self.nombre} ({self.institucion})"

    @property
    def nombre_completo(self):
        return f"{self.apellido} {self.nombre}"

    @property
    def tiene_evaluacion(self):
        return hasattr(self, 'evaluacion_postulante')


class EvaluacionPostulante(models.Model):
    """
    Evaluación de los 3 criterios para clasificar al postulante.
    Escala 0–100 en cada dimensión.
    """
    CLASIFICACION_CHOICES = [
        ('APTO',        'Apto'),
        ('CONDICIONAL', 'Condicional'),
        ('NO_APTO',     'No Apto'),
    ]

    postulante      = models.OneToOneField(Postulante,
        on_delete=models.CASCADE, related_name='evaluacion_postulante')
    evaluador       = models.ForeignKey(Usuario,
        on_delete=models.SET_NULL, null=True)
    fecha           = models.DateTimeField(auto_now_add=True)

    # Puntajes por criterio (0–100)
    resistencia     = models.FloatField(default=0)
    fuerza          = models.FloatField(default=0)
    velocidad       = models.FloatField(default=0)
    tecnica_basica  = models.FloatField(default=0)
    coordinacion    = models.FloatField(default=0)
    precision       = models.FloatField(default=0)
    disciplina      = models.FloatField(default=0)
    actitud         = models.FloatField(default=0)
    trabajo_equipo  = models.FloatField(default=0)

    puntaje_fisico  = models.FloatField(default=0,
        help_text="Promedio ponderado de resistencia+fuerza+velocidad (peso 40%)")
    puntaje_tecnico = models.FloatField(default=0,
        help_text="Promedio ponderado técnica+coordinación+precisión (peso 40%)")
    puntaje_actitud = models.FloatField(default=0,
        help_text="Promedio ponderado disciplina+actitud+trabajo_equipo (peso 20%)")
    puntaje_total   = models.FloatField(default=0)

    clasificacion_ml = models.CharField(max_length=20,
        choices=CLASIFICACION_CHOICES, default='CONDICIONAL')
    confianza_ml    = models.FloatField(default=0,
        help_text="Porcentaje de confianza del modelo (0–100)")
    observaciones   = models.TextField(blank=True)

    class Meta:
        verbose_name        = 'Evaluación de Postulante'
        verbose_name_plural = 'Evaluaciones de Postulantes'

    def __str__(self):
        return f"Eval. {self.postulante} — {self.puntaje_total:.1f}"

    def calcular_puntajes(self):
        """Calcula puntajes ponderados y clasificación ML."""
        # Categoría Físico (40%)
        self.puntaje_fisico = (
            self.resistencia + self.fuerza + self.velocidad) / 3.0

        # Categoría Técnico (40%)
        self.puntaje_tecnico = (
            self.tecnica_basica + self.coordinacion + self.precision) / 3.0

        # Categoría Actitud (20%)
        self.puntaje_actitud = (
            self.disciplina + self.actitud + self.trabajo_equipo) / 3.0

        # Puntaje total ponderado
        self.puntaje_total = (
            self.puntaje_fisico  * 0.40 +
            self.puntaje_tecnico * 0.40 +
            self.puntaje_actitud * 0.20
        )

        # Clasificación ML (regla ponderada + umbral dinámico)
        self._clasificar_ml()

    def _clasificar_ml(self):
        """
        Clasificación basada en lógica de negocio militar.
        Criterio de rechazo: si cualquier categoría < 50 → NO_APTO inmediato.
        Criterio aprobación: puntaje_total >= puntaje_minimo convocatoria.
        """
        puntaje_minimo = self.postulante.convocatoria.puntaje_minimo

        # Fallo crítico en alguna categoría
        categorias = [self.puntaje_fisico, self.puntaje_tecnico, self.puntaje_actitud]
        if any(c < 40 for c in categorias):
            self.clasificacion_ml = 'NO_APTO'
            minimo = min(categorias)
            self.confianza_ml = max(0, (40 - minimo) / 40 * 100)
            return

        # Zona APTO
        if self.puntaje_total >= puntaje_minimo:
            self.clasificacion_ml = 'APTO'
            self.confianza_ml = min(100,
                (self.puntaje_total - puntaje_minimo) / (100 - puntaje_minimo) * 100 + 60)
            return

        # Zona CONDICIONAL (entre puntaje_minimo-10 y puntaje_minimo)
        if self.puntaje_total >= puntaje_minimo - 10:
            self.clasificacion_ml = 'CONDICIONAL'
            rango = 10
            self.confianza_ml = (self.puntaje_total - (puntaje_minimo - rango)) / rango * 100
            return

        self.clasificacion_ml = 'NO_APTO'
        self.confianza_ml = max(0,
            self.puntaje_total / (puntaje_minimo - 10) * 100)
