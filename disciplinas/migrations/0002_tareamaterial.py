import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('disciplinas', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='TareaMaterial',
            fields=[
                ('id',           models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo',       models.CharField(max_length=200)),
                ('descripcion',  models.TextField(blank=True, default='')),
                ('tipo',         models.CharField(choices=[('TAREA','Tarea'),('MATERIAL','Material'),('RECURSO','Recurso'),('EXAMEN','Examen'),('LECTURA','Lectura')], default='MATERIAL', max_length=20)),
                ('archivo_url',  models.TextField(blank=True, default='')),
                ('fecha_limite', models.DateField(blank=True, null=True)),
                ('activo',       models.BooleanField(default=True)),
                ('creado_en',    models.DateTimeField(auto_now_add=True)),
                ('disciplina',   models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tareas_materiales', to='disciplinas.disciplina')),
                ('creado_por',   models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='tareas_creadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-creado_en']},
        ),
    ]