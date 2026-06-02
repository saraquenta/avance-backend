from django.db import models


class Disciplina(models.Model):
    TIPOS = [
        ("TEORICA",  "Teórica"),
        ("PRACTICA", "Práctica"),
        ("MIXTA",    "Mixta"),
    ]

    nombre           = models.CharField(max_length=200)
    descripcion      = models.TextField(blank=True, default="")
    tipo             = models.CharField(max_length=10, choices=TIPOS, default="MIXTA")
    puntaje_maximo   = models.FloatField(default=100)
    peso_porcentual  = models.FloatField(default=0)
    docente_asignado = models.ForeignKey(
        "usuarios.Usuario",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="disciplinas_asignadas",
    )
    activa       = models.BooleanField(default=True)
    creado_por   = models.ForeignKey(
        "usuarios.Usuario",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="disciplinas_creadas",
    )
    creado_en    = models.DateTimeField(auto_now_add=True)
    modificado_en= models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.tipo})"


class TareaMaterial(models.Model):
    TIPOS = [
        ("TAREA",    "Tarea"),
        ("MATERIAL", "Material"),
        ("RECURSO",  "Recurso"),
        ("EXAMEN",   "Examen"),
        ("LECTURA",  "Lectura"),
    ]

    disciplina   = models.ForeignKey(
        Disciplina, on_delete=models.CASCADE,
        related_name="tareas_materiales",
    )
    titulo       = models.CharField(max_length=200)
    descripcion  = models.TextField(blank=True, default="")
    tipo         = models.CharField(max_length=20, choices=TIPOS, default="MATERIAL")
    archivo_url  = models.TextField(blank=True, default="")
    fecha_limite = models.DateField(null=True, blank=True)
    creado_por   = models.ForeignKey(
        "usuarios.Usuario",
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name="tareas_creadas",
    )
    creado_en    = models.DateTimeField(auto_now_add=True)
    activo       = models.BooleanField(default=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"{self.titulo} ({self.disciplina.nombre})"