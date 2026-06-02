from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('disciplinas', '0002_tareamaterial'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            ALTER TABLE disciplinas_disciplina
                ADD COLUMN IF NOT EXISTS descripcion    TEXT        NOT NULL DEFAULT '',
                ADD COLUMN IF NOT EXISTS tipo           VARCHAR(10) NOT NULL DEFAULT 'MIXTA',
                ADD COLUMN IF NOT EXISTS puntaje_maximo DOUBLE PRECISION NOT NULL DEFAULT 100,
                ADD COLUMN IF NOT EXISTS peso_porcentual DOUBLE PRECISION NOT NULL DEFAULT 0,
                ADD COLUMN IF NOT EXISTS activa         BOOLEAN NOT NULL DEFAULT TRUE,
                ADD COLUMN IF NOT EXISTS docente_asignado_id INTEGER REFERENCES usuarios_usuario(id) ON DELETE SET NULL,
                ADD COLUMN IF NOT EXISTS creado_por_id  INTEGER REFERENCES usuarios_usuario(id) ON DELETE SET NULL,
                ADD COLUMN IF NOT EXISTS creado_en      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                ADD COLUMN IF NOT EXISTS modificado_en  TIMESTAMPTZ NOT NULL DEFAULT NOW();
            """,
            reverse_sql="""
            ALTER TABLE disciplinas_disciplina
                DROP COLUMN IF EXISTS descripcion,
                DROP COLUMN IF EXISTS tipo,
                DROP COLUMN IF EXISTS puntaje_maximo,
                DROP COLUMN IF EXISTS peso_porcentual,
                DROP COLUMN IF EXISTS activa,
                DROP COLUMN IF EXISTS docente_asignado_id,
                DROP COLUMN IF EXISTS creado_por_id,
                DROP COLUMN IF EXISTS creado_en,
                DROP COLUMN IF EXISTS modificado_en;
            """,
        ),
    ]