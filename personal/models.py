from django.db import models

class PersonalMilitar(models.Model):
    RANGO_CHOICES = [
        ('GENERAL', 'General'),
        ('CORONEL', 'Coronel'),
        ('TENIENTE_CORONEL', 'Teniente Coronel'),
        ('MAYOR', 'Mayor'),
        ('CAPITAN', 'Capitán'),
        ('TENIENTE', 'Teniente'),
        ('SUBTENIENTE', 'Subteniente'),
        ('SARGENTO', 'Sargento'),
        ('CABO', 'Cabo'),
        ('SOLDADO', 'Soldado'),
    ]
    ESTADO_CHOICES = [
        ('ACTIVO', 'Activo'),
        ('INACTIVO', 'Inactivo'),
        ('BAJA', 'Baja'),
    ]
    ESPECIALIDAD_CHOICES = [
        ('KARATE', 'Karate'),
        ('JUDO', 'Judo'),
        ('TAEKWONDO', 'Taekwondo'),
        ('BOXEO', 'Boxeo'),
        ('DEFENSA_PERSONAL', 'Defensa Personal'),
    ]

    nombre        = models.CharField(max_length=100)
    apellido      = models.CharField(max_length=100)
    ci            = models.CharField(max_length=20, unique=True)
    rango         = models.CharField(max_length=30, choices=RANGO_CHOICES)
    especialidad  = models.CharField(max_length=30, choices=ESPECIALIDAD_CHOICES)
    estado        = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='ACTIVO')
    fecha_ingreso = models.DateField()
    observaciones = models.TextField(blank=True)
    creado_en     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['apellido', 'nombre']
        verbose_name = 'Personal Militar'
        verbose_name_plural = 'Personal Militar'

    def __str__(self):
        return f"{self.rango} - {self.apellido} {self.nombre}"