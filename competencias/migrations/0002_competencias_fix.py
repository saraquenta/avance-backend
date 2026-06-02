from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('competencias', '0001_initial'),
    ]

    operations = [
        # ── Agregar video_url_texto ───────────────────────────────────────
        migrations.AddField(
            model_name='resultadocompetencia',
            name='video_url_texto',
            field=models.TextField(
                blank=True,
                default='',
                verbose_name='URL del video (Drive/YouTube)',
            ),
        ),

        # ── Agregar fotos_evidencia ───────────────────────────────────────
        migrations.AddField(
            model_name='resultadocompetencia',
            name='fotos_evidencia',
            field=models.JSONField(
                blank=True,
                default=list,
                verbose_name='Fotos de evidencia (URLs)',
            ),
        ),

        # ── Ampliar max_length del campo estado y agregar PENDIENTE_APROBACION ──
        migrations.AlterField(
            model_name='competencia',
            name='estado',
            field=models.CharField(
                choices=[
                    ('ABIERTA',              'Abierta'),
                    ('EN_CURSO',             'En Curso'),
                    ('PENDIENTE_APROBACION', 'Pendiente Aprobación'),
                    ('FINALIZADA',           'Finalizada'),
                ],
                default='ABIERTA',
                max_length=25,
            ),
        ),
    ]