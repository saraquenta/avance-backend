from django.db import models
class Merito(models.Model):
    TIPO_CHOICES = [
        ('Disciplina', 'Disciplina'),
        ('Mejora Continua', 'Mejora Continua'),
        ('Dedicación', 'Dedicación'),
        ('Excelencia Académica', 'Excelencia Académica'),
        ('Liderazgo', 'Liderazgo'),
        ('Otro', 'Otro'),
    ]
 
    # ForeignKey a PersonalMilitar (del app "personal" existente)
    cursante      = models.ForeignKey(
        'personal.PersonalMilitar',
        on_delete=models.CASCADE,
        related_name='meritos'
    )
    tipo_merito   = models.CharField(max_length=30, choices=TIPO_CHOICES)
    gestion       = models.IntegerField(verbose_name='Gestión (año)')
    justificacion = models.TextField()
    otorgado_por  = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='meritos_otorgados'
    )
    fecha         = models.DateField(auto_now_add=True)
 
    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Mérito'
        verbose_name_plural = 'Méritos'
 
    def __str__(self):
        return f"{self.cursante} – {self.tipo_merito} ({self.gestion})"
 
 