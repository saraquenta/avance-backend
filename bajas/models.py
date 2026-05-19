from django.db import models
class Baja(models.Model):
    MOTIVO_CHOICES = [
        ('Bajo Rendimiento', 'Bajo Rendimiento'),
        ('Médico', 'Médico'),
        ('Disciplinario', 'Disciplinario'),
        ('Voluntario', 'Voluntario'),
        ('Problemas Disciplinarios', 'Problemas Disciplinarios'),
        ('Problemas de Salud', 'Problemas de Salud'),
        ('Otros', 'Otros'),
    ]
    ESTADO_CHOICES = [
        ('Pendiente', 'Pendiente'),
        ('Confirmada', 'Confirmada'),
        ('Rechazada', 'Rechazada'),
    ]
 
    cursante           = models.ForeignKey(
        'personal.PersonalMilitar',
        on_delete=models.CASCADE,
        related_name='bajas'
    )
    motivo             = models.CharField(max_length=40, choices=MOTIVO_CHOICES)
    fecha_baja         = models.DateField()
    observaciones      = models.TextField()
    documento_respaldo = models.CharField(max_length=255, blank=True)
    estado             = models.CharField(max_length=15, choices=ESTADO_CHOICES, default='Pendiente')
    aprobado_por       = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='bajas_aprobadas'
    )
    creado_en          = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-fecha_baja']
        verbose_name = 'Baja'
        verbose_name_plural = 'Bajas'
 
    def __str__(self):
        return f"{self.cursante} – {self.motivo} ({self.estado})"
 