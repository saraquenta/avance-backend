# backend/evaluaciones/management/commands/seed_docente.py
#
# USO: python manage.py seed_docente
# Crea evaluaciones enlazadas a disciplinas para el docente,
# asegura que existan disciplinas y llena datos de prueba.

import random
from datetime import date
from django.core.management.base import BaseCommand
from django.db import transaction, connection

from evaluaciones.models import (
    CategoriaEvaluacion, CriterioEvaluacion,
    Evaluacion, DetalleEvaluacion,
)

VIDEOS_DEMO = [
    'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
    'https://www.youtube.com/watch?v=L_jWHffIx5E',
    'https://www.youtube.com/watch?v=9bZkp7q19f0',
    '',  # algunos sin video
    '',
]

PERIODOS_DOCENTE = [
    ('2025-04-10', 'Primer Parcial 2025'),
    ('2025-07-15', 'Segundo Parcial 2025'),
    ('2025-10-20', 'Tercer Parcial 2025'),
    ('2026-02-05', 'Primer Parcial 2026'),
    ('2026-04-25', 'Segundo Parcial 2026'),
]


class Command(BaseCommand):
    help = 'Siembra evaluaciones del docente con disciplinas y videos de evidencia'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Borra evaluaciones del docente antes de sembrar')

    def _reset_seq(self, table):
        try:
            with connection.cursor() as cur:
                cur.execute(f"""
                    SELECT setval(pg_get_serial_sequence('{table}','id'),
                    COALESCE((SELECT MAX(id) FROM {table}),0)+1,false);
                """)
        except Exception:
            pass

    def handle(self, *args, **options):
        from personal.models import PersonalMilitar
        from usuarios.models import Usuario
        from disciplinas.models import Disciplina

        # ── Obtener docente ────────────────────────────────────────────────
        docente = Usuario.objects.filter(rol='DOCENTE').first()
        if not docente:
            self.stdout.write(self.style.WARNING(
                '⚠️  No hay usuarios con rol DOCENTE. '
                'Ejecuta: python manage.py crear_docente'))
            docente = Usuario.objects.filter(is_staff=True).first()
            if not docente:
                self.stderr.write(self.style.ERROR('❌ No hay usuarios disponibles.'))
                return
        self.stdout.write(f'👤 Docente: {docente.username} ({docente.rol})')

        # ── Obtener o crear disciplinas ────────────────────────────────────
        DISCIPLINAS_BASE = [
            {'nombre':'Karate',          'codigo':'KAR-01', 'tipo':'Arte Marcial',       'teoria_pct':30,'practica_pct':60,'otros_pct':10},
            {'nombre':'Judo',            'codigo':'JUD-02', 'tipo':'Arte Marcial',       'teoria_pct':25,'practica_pct':65,'otros_pct':10},
            {'nombre':'Taekwondo',       'codigo':'TAE-03', 'tipo':'Arte Marcial',       'teoria_pct':20,'practica_pct':70,'otros_pct':10},
            {'nombre':'Defensa Personal','codigo':'DEF-04', 'tipo':'Defensa Personal',   'teoria_pct':15,'practica_pct':75,'otros_pct':10},
            {'nombre':'Boxeo',           'codigo':'BOX-05', 'tipo':'Deporte de Combate', 'teoria_pct':20,'practica_pct':70,'otros_pct':10},
        ]
        disciplinas_obj = []
        for d in DISCIPLINAS_BASE:
            obj, created = Disciplina.objects.get_or_create(
                codigo=d['codigo'],
                defaults={k:v for k,v in d.items() if k != 'codigo'}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'   ✅ Disciplina creada: {obj.nombre}'))
            disciplinas_obj.append(obj)
        self.stdout.write(f'   → {len(disciplinas_obj)} disciplinas disponibles\n')

        # ── Personal activo ────────────────────────────────────────────────
        personal_list = list(PersonalMilitar.objects.filter(estado='ACTIVO').order_by('id'))
        if not personal_list:
            self.stderr.write(self.style.ERROR('❌ No hay personal activo.'))
            return

        # ── Categorías y criterios ─────────────────────────────────────────
        categorias = list(CategoriaEvaluacion.objects.prefetch_related('criterios').all())
        if not categorias:
            self.stderr.write(self.style.ERROR(
                '❌ No hay categorías. Ejecuta: python manage.py seed_evaluaciones'))
            return

        # ── Reset opcional ─────────────────────────────────────────────────
        if options['reset']:
            n = Evaluacion.objects.filter(evaluador=docente).count()
            DetalleEvaluacion.objects.filter(evaluacion__evaluador=docente).delete()
            Evaluacion.objects.filter(evaluador=docente).delete()
            self.stdout.write(self.style.WARNING(f'🗑  Borradas {n} evaluaciones del docente'))

        # ── Sincronizar secuencias ─────────────────────────────────────────
        for t in ['evaluaciones_evaluacion', 'evaluaciones_detalleevaluacion',
                  'disciplinas_disciplina']:
            self._reset_seq(t)

        # ── Crear evaluaciones por disciplina ──────────────────────────────
        self.stdout.write(f'👥 Personal: {len(personal_list)} cursantes | Períodos: {len(PERIODOS_DOCENTE)}\n')
        total = 0

        # Asignar cada cursante a una disciplina principal
        for idx, p in enumerate(personal_list):
            disciplina = disciplinas_obj[idx % len(disciplinas_obj)]

            # 5 evaluaciones con puntajes variados según perfil
            if idx % 4 == 0:
                bases = [85, 88, 90, 87, 92]   # excelente
            elif idx % 4 == 1:
                bases = [70, 72, 68, 74, 71]   # regular
            elif idx % 4 == 2:
                bases = [44, 47, 52, 50, 48]   # en riesgo
            else:
                bases = [55, 61, 67, 72, 76]   # mejorando

            for i, (fecha_str, periodo) in enumerate(PERIODOS_DOCENTE):
                if i >= len(bases):
                    break
                base = bases[i]
                puntajes = {}
                for cat in categorias:
                    for cr in cat.criterios.all():
                        puntajes[cr.id] = max(0, min(100, base + random.randint(-6, 6)))

                puntaje_total = 0.0
                for cat in categorias:
                    crs = list(cat.criterios.all())
                    if crs:
                        pw = cat.peso / len(crs)
                        for cr in crs:
                            puntaje_total += puntajes[cr.id] * (pw / 100)
                puntaje_total = round(puntaje_total, 2)

                video = random.choice(VIDEOS_DEMO)

                try:
                    with transaction.atomic():
                        self._reset_seq('evaluaciones_evaluacion')
                        ev = Evaluacion.objects.create(
                            personal      = p,
                            evaluador     = docente,
                            fecha         = date.fromisoformat(fecha_str),
                            periodo       = periodo,
                            puntaje_total = puntaje_total,
                            disciplina    = disciplina,
                            video_prueba  = video,
                            observaciones = self._obs(puntaje_total),
                        )
                        self._reset_seq('evaluaciones_detalleevaluacion')
                        for cat in categorias:
                            for cr in cat.criterios.all():
                                DetalleEvaluacion.objects.create(
                                    evaluacion=ev, criterio=cr, puntaje=puntajes[cr.id])
                        total += 1
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'   ⚠️ Error {p.apellido}/{periodo}: {e}'))

            self.stdout.write(
                f'   📘 {p.apellido} {p.nombre:<20} → {disciplina.nombre:<16} | '
                f'{len(PERIODOS_DOCENTE)} evals | promedio ~{sum(bases)//len(bases)}'
            )

        # ── Méritos para puntajes >= 85 ────────────────────────────────────
        meritos_n = 0
        try:
            from meritos.models import Merito
            for ev in Evaluacion.objects.filter(evaluador=docente, puntaje_total__gte=85):
                ya = Merito.objects.filter(
                    cursante=ev.personal, gestion=ev.fecha.year,
                    tipo_merito='Excelencia Académica',
                    justificacion__icontains=ev.periodo,
                ).exists()
                if not ya:
                    self._reset_seq('meritos_merito')
                    Merito.objects.create(
                        cursante      = ev.personal,
                        tipo_merito   = 'Excelencia Académica',
                        gestion       = ev.fecha.year,
                        justificacion = (
                            f'Puntaje sobresaliente de {ev.puntaje_total} pts '
                            f'en "{ev.periodo}" — Disciplina: {ev.disciplina}. '
                            f'Docente evaluador: {docente.get_full_name() or docente.username}.'
                        ),
                        otorgado_por=docente,
                    )
                    meritos_n += 1
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Méritos: {e}'))

        self.stdout.write('\n' + '═' * 55)
        self.stdout.write(self.style.SUCCESS(
            f'✅ SEED DOCENTE COMPLETADO\n'
            f'   Evaluaciones : {total}\n'
            f'   Méritos      : {meritos_n}\n'
            f'   Docente      : {docente.username}\n'
            f'   Disciplinas  : {len(disciplinas_obj)}'
        ))
        self.stdout.write('═' * 55)

    @staticmethod
    def _obs(p):
        if p >= 90: return 'Dominio completo. Rendimiento excepcional en la disciplina.'
        if p >= 85: return 'Excelente técnica. Supera los estándares de la materia.'
        if p >= 70: return 'Buen rendimiento. Continuar reforzando técnicas específicas.'
        if p >= 50: return 'Rendimiento aceptable. Requiere mayor práctica.'
        return 'APLAZADO. No alcanzó el mínimo requerido. Plan de refuerzo necesario.'