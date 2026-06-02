import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Disciplina',
            fields=[
                ('id',              models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre',          models.CharField(max_length=200)),
                ('descripcion',     models.TextField(blank=True, default='')),
                ('tipo',            models.CharField(choices=[('TEORICA','Teórica'),('PRACTICA','Práctica'),('MIXTA','Mixta')], default='MIXTA', max_length=10)),
                ('puntaje_maximo',  models.FloatField(default=100)),
                ('peso_porcentual', models.FloatField(default=0)),
                ('activa',          models.BooleanField(default=True)),
                ('creado_en',       models.DateTimeField(auto_now_add=True)),
                ('modificado_en',   models.DateTimeField(auto_now=True)),
                ('docente_asignado',models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='disciplinas_asignadas', to=settings.AUTH_USER_MODEL)),
                ('creado_por',      models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='disciplinas_creadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['nombre']},
        ),
    ]