# backend/evaluaciones/management/commands/seed_evaluaciones.py
import random
from datetime import date
from django.core.management.base import BaseCommand
from django.db import transaction, connection

from evaluaciones.models import (
    CategoriaEvaluacion, CriterioEvaluacion,
    Evaluacion, DetalleEvaluacion,
)

ESTRUCTURA = [
    {
        'nombre': 'Físico', 'peso': 40.0,
        'criterios': [
            ('Resistencia Física',   'Capacidad aeróbica y anaeróbica en pruebas de campo'),
            ('Fuerza Muscular',      'Evaluación de fuerza en miembros superiores e inferiores'),
            ('Velocidad y Reflejos', 'Tiempo de reacción y velocidad en desplazamiento'),
            ('Coordinación Motora',  'Habilidad para coordinar movimientos complejos'),
        ],
    },
    {
        'nombre': 'Técnico', 'peso': 40.0,
        'criterios': [
            ('Técnica Básica',       'Dominio de los fundamentos técnicos de la disciplina'),
            ('Técnica Avanzada',     'Aplicación de técnicas de alto nivel en situaciones reales'),
            ('Táctica y Estrategia', 'Capacidad de análisis y toma de decisiones en combate'),
            ('Precisión',            'Exactitud en la ejecución de movimientos y técnicas'),
        ],
    },
    {
        'nombre': 'Actitudinal', 'peso': 20.0,
        'criterios': [
            ('Disciplina Militar',    'Cumplimiento de normas, puntualidad y respeto al reglamento'),
            ('Actitud Marcial',       'Postura, presencia y actitud en el campo de entrenamiento'),
            ('Trabajo en Equipo',     'Capacidad de colaboración y apoyo a compañeros'),
            ('Liderazgo Situacional', 'Iniciativa y toma de responsabilidad en situaciones clave'),
        ],
    },
]

PERIODOS = [
    ('2025-03-15', 'Primer Trimestre 2025'),
    ('2025-06-20', 'Segundo Trimestre 2025'),
    ('2025-09-12', 'Tercer Trimestre 2025'),
    ('2025-12-05', 'Cuarto Trimestre 2025'),
    ('2026-03-10', 'Primer Trimestre 2026'),
    ('2026-05-08', 'Segundo Trimestre 2026'),
]


class Command(BaseCommand):
    help = 'Siembra categorías, criterios y evaluaciones reales para pruebas del Módulo 2'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Elimina evaluaciones, detalles y méritos antes de sembrar')

    # ── Resetear secuencia de PostgreSQL ──────────────────────────────────
    def _reset_seq(self, table, col='id'):
        try:
            with connection.cursor() as cur:
                cur.execute(f"""
                    SELECT setval(
                        pg_get_serial_sequence('{table}', '{col}'),
                        COALESCE((SELECT MAX({col}) FROM {table}), 0) + 1,
                        false
                    );
                """)
        except Exception:
            pass  # Si falla (ej. tabla vacía), continuar

    # ── Limpiar categorías duplicadas ─────────────────────────────────────
    def _limpiar_duplicados_categorias(self):
        """
        Mantiene solo el primer registro de cada nombre en CategoriaEvaluacion
        y elimina los duplicados junto con sus criterios.
        """
        nombres = ESTRUCTURA  # solo los 3 nombres
        eliminados = 0
        for bloque in nombres:
            nombre = bloque['nombre']
            cats = list(CategoriaEvaluacion.objects.filter(nombre=nombre).order_by('id'))
            if len(cats) <= 1:
                continue
            # Conservar el primero, borrar el resto (en cascada borra sus criterios)
            ids_a_borrar = [c.id for c in cats[1:]]
            CriterioEvaluacion.objects.filter(categoria_id__in=ids_a_borrar).delete()
            CategoriaEvaluacion.objects.filter(id__in=ids_a_borrar).delete()
            eliminados += len(ids_a_borrar)
            self.stdout.write(self.style.WARNING(
                f'   🧹 Duplicados eliminados para "{nombre}": {len(ids_a_borrar)} extra(s)'))
        if eliminados:
            self.stdout.write(f'   → {eliminados} categorías duplicadas eliminadas\n')

    def handle(self, *args, **options):
        from personal.models import PersonalMilitar
        from usuarios.models import Usuario

        # ── Reset opcional ─────────────────────────────────────────────────
        if options['reset']:
            with transaction.atomic():
                det = DetalleEvaluacion.objects.count()
                evs = Evaluacion.objects.count()
                DetalleEvaluacion.objects.all().delete()
                Evaluacion.objects.all().delete()
                try:
                    from meritos.models import Merito
                    mer = Merito.objects.count()
                    Merito.objects.all().delete()
                    self.stdout.write(self.style.WARNING(
                        f'🗑  Borrados: {evs} evaluaciones, {det} detalles, {mer} méritos'))
                except Exception:
                    self.stdout.write(self.style.WARNING(
                        f'🗑  Borrados: {evs} evaluaciones, {det} detalles'))

        # ── Sincronizar secuencias ─────────────────────────────────────────
        self.stdout.write('🔧 Sincronizando secuencias de PostgreSQL…')
        for tbl in ['evaluaciones_categoriaevaluacion',
                    'evaluaciones_criterioevaluacion',
                    'evaluaciones_evaluacion',
                    'evaluaciones_detalleevaluacion',
                    'meritos_merito']:
            self._reset_seq(tbl)
        self.stdout.write('   ✅ Secuencias sincronizadas\n')

        # ── Limpiar duplicados de categorías ──────────────────────────────
        self.stdout.write('🧹 Verificando duplicados en categorías…')
        with transaction.atomic():
            self._limpiar_duplicados_categorias()

        # ── Crear/verificar categorías y criterios ─────────────────────────
        self.stdout.write('📂 Verificando categorías y criterios…')
        categorias_obj = []
        with transaction.atomic():
            for bloque in ESTRUCTURA:
                # Buscar UNA sola categoría (ya no hay duplicados)
                cat = CategoriaEvaluacion.objects.filter(nombre=bloque['nombre']).first()
                if cat is None:
                    cat = CategoriaEvaluacion.objects.create(
                        nombre=bloque['nombre'], peso=bloque['peso'])
                    self.stdout.write(self.style.SUCCESS(
                        f'   ✅ Categoría creada: {cat.nombre} (peso {cat.peso}%)'))
                else:
                    self.stdout.write(f'   ℹ️  Categoría existente: {cat.nombre}')

                for nombre_cr, desc_cr in bloque['criterios']:
                    cr_qs = CriterioEvaluacion.objects.filter(categoria=cat, nombre=nombre_cr)
                    if not cr_qs.exists():
                        CriterioEvaluacion.objects.create(
                            categoria=cat, nombre=nombre_cr, descripcion=desc_cr)
                        self.stdout.write(f'      + Criterio: {nombre_cr}')
                    elif cr_qs.count() > 1:
                        # Eliminar duplicados de criterios también
                        ids = list(cr_qs.values_list('id', flat=True))
                        CriterioEvaluacion.objects.filter(id__in=ids[1:]).delete()

                categorias_obj.append(cat)

        # Resetear secuencias después de crear categorías/criterios
        for tbl in ['evaluaciones_evaluacion', 'evaluaciones_detalleevaluacion',
                    'evaluaciones_categoriaevaluacion', 'evaluaciones_criterioevaluacion']:
            self._reset_seq(tbl)

        # Recargar con relaciones
        categorias_obj = list(
            CategoriaEvaluacion.objects.filter(
                nombre__in=[b['nombre'] for b in ESTRUCTURA]
            ).prefetch_related('criterios').order_by('id')
        )
        # Eliminar duplicados en la lista en memoria (por si acaso)
        seen, categorias_unicas = set(), []
        for c in categorias_obj:
            if c.nombre not in seen:
                seen.add(c.nombre)
                categorias_unicas.append(c)
        categorias_obj = categorias_unicas

        total_criterios = sum(cat.criterios.count() for cat in categorias_obj)
        self.stdout.write(f'\n   → {len(categorias_obj)} categorías | {total_criterios} criterios listos\n')

        # ── Personal y evaluador ───────────────────────────────────────────
        personal_list = list(PersonalMilitar.objects.filter(estado='ACTIVO').order_by('id'))
        if not personal_list:
            self.stderr.write(self.style.ERROR(
                '❌ No hay personal militar ACTIVO. Crea cursantes primero.'))
            return

        evaluador = (
            Usuario.objects.filter(is_staff=True).first()
            or Usuario.objects.first()
        )
        if not evaluador:
            self.stderr.write(self.style.ERROR('❌ No hay usuarios en el sistema.'))
            return

        self.stdout.write(f'👤 Evaluador     : {evaluador.username}')
        self.stdout.write(f'👥 Personal activo: {len(personal_list)} cursante(s)\n')

        # ── Perfiles ───────────────────────────────────────────────────────
        def slice_g(lst, a, b):
            i, j = int(len(lst) * a), int(len(lst) * b)
            return lst[i:j] if j > i else ([lst[i]] if i < len(lst) else [])

        excelentes = slice_g(personal_list, 0.00, 0.25)
        regulares  = slice_g(personal_list, 0.25, 0.50)
        en_riesgo  = slice_g(personal_list, 0.50, 0.75)
        mejorando  = slice_g(personal_list, 0.75, 1.00)

        if not en_riesgo  and personal_list: en_riesgo  = [personal_list[-1]]
        if not excelentes and personal_list: excelentes = [personal_list[0]]

        self.stdout.write('📂 Perfiles asignados:')
        self.stdout.write(f'   ⭐ Excelentes : {len(excelentes)}')
        self.stdout.write(f'   📘 Regulares  : {len(regulares)}')
        self.stdout.write(f'   ⚠️  En Riesgo : {len(en_riesgo)}')
        self.stdout.write(f'   📈 Mejorando  : {len(mejorando)}\n')

        total_creadas = 0
        total_meritos = 0

        for p in excelentes:
            evs = self._crear_evaluaciones(p, evaluador, categorias_obj, [88,90,87,92,91,94])
            total_creadas += len(evs)
            mer = self._crear_meritos(p, evs, evaluador)
            total_meritos += mer
            self.stdout.write(self.style.SUCCESS(
                f'   ✅ EXCELENTE  {p.apellido} {p.nombre} — {len(evs)} evals | {mer} méritos'))

        for p in regulares:
            evs = self._crear_evaluaciones(p, evaluador, categorias_obj, [68,72,70,74,71,73])
            total_creadas += len(evs)
            self.stdout.write(
                f'   📘 REGULAR    {p.apellido} {p.nombre} — {len(evs)} evals')

        for p in en_riesgo:
            evs = self._crear_evaluaciones(p, evaluador, categorias_obj, [42,46,53,51,48,55])
            total_creadas += len(evs)
            aplazadas = sum(1 for ev in evs if ev.puntaje_total < 50)
            self.stdout.write(self.style.WARNING(
                f'   ⚠️  RIESGO     {p.apellido} {p.nombre} — {len(evs)} evals | '
                f'{aplazadas} APLAZADAS → alerta de baja activa'))

        for p in mejorando:
            evs = self._crear_evaluaciones(p, evaluador, categorias_obj, [52,58,64,69,73,78])
            total_creadas += len(evs)
            self.stdout.write(
                f'   📈 MEJORANDO  {p.apellido} {p.nombre} — {len(evs)} evals | tendencia 52→78')

        # ── Resumen ────────────────────────────────────────────────────────
        self.stdout.write('\n' + '═' * 55)
        self.stdout.write(self.style.SUCCESS(
            f'✅ SEED COMPLETADO\n'
            f'   Evaluaciones creadas : {total_creadas}\n'
            f'   Méritos generados    : {total_meritos}\n'
            f'   Personal afectado    : {len(personal_list)} cursantes'
        ))
        self.stdout.write('═' * 55)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _calcular_ponderado(self, puntajes_dict, categorias_obj):
        total = 0.0
        for cat in categorias_obj:
            criterios_cat = list(cat.criterios.all())
            n = len(criterios_cat)
            if n == 0: continue
            peso_crit = cat.peso / n
            for cr in criterios_cat:
                total += puntajes_dict.get(cr.id, 0) * (peso_crit / 100)
        return round(total, 2)

    def _crear_evaluaciones(self, personal, evaluador, categorias_obj, bases):
        creadas = []
        for i, (fecha_str, nombre_periodo) in enumerate(PERIODOS):
            if i >= len(bases): break
            base = bases[i]
            puntajes = {}
            for cat in categorias_obj:
                for cr in cat.criterios.all():
                    puntajes[cr.id] = max(0, min(100, base + random.randint(-7, 7)))
            puntaje_total = self._calcular_ponderado(puntajes, categorias_obj)
            try:
                with transaction.atomic():
                    self._reset_seq('evaluaciones_evaluacion')
                    ev = Evaluacion.objects.create(
                        personal=personal, evaluador=evaluador,
                        fecha=date.fromisoformat(fecha_str),
                        periodo=nombre_periodo,
                        puntaje_total=puntaje_total,
                        observaciones=self._observacion(puntaje_total),
                    )
                    self._reset_seq('evaluaciones_detalleevaluacion')
                    for cat in categorias_obj:
                        for cr in cat.criterios.all():
                            DetalleEvaluacion.objects.create(
                                evaluacion=ev, criterio=cr, puntaje=puntajes[cr.id])
                    creadas.append(ev)
            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f'      ⚠️ Error {personal.apellido}/{nombre_periodo}: {e}'))
        return creadas

    def _crear_meritos(self, personal, evaluaciones, evaluador):
        try:
            from meritos.models import Merito
        except ImportError:
            return 0
        count = 0
        for ev in evaluaciones:
            if ev.puntaje_total < 85: continue
            ya = Merito.objects.filter(
                cursante=personal, gestion=ev.fecha.year,
                tipo_merito='Excelencia Académica',
                justificacion__icontains=ev.periodo,
            ).exists()
            if not ya:
                try:
                    with transaction.atomic():
                        self._reset_seq('meritos_merito')
                        Merito.objects.create(
                            cursante=personal,
                            tipo_merito='Excelencia Académica',
                            gestion=ev.fecha.year,
                            justificacion=(
                                f'Puntaje sobresaliente de {ev.puntaje_total} pts '
                                f'en el período "{ev.periodo}". '
                                f'Generado automáticamente por el sistema EAME.'
                            ),
                            otorgado_por=evaluador,
                        )
                        count += 1
                except Exception:
                    pass
        promedios = [ev.puntaje_total for ev in evaluaciones]
        if len(promedios) >= 3 and min(promedios) >= 80:
            ya = Merito.objects.filter(
                cursante=personal, tipo_merito='Disciplina',
                gestion=date.today().year).exists()
            if not ya:
                try:
                    with transaction.atomic():
                        self._reset_seq('meritos_merito')
                        Merito.objects.create(
                            cursante=personal, tipo_merito='Disciplina',
                            gestion=date.today().year,
                            justificacion=(
                                f'Rendimiento consistente a lo largo de {len(evaluaciones)} '
                                f'evaluaciones. Mínimo: {min(promedios)} pts.'
                            ),
                            otorgado_por=evaluador,
                        )
                        count += 1
                except Exception:
                    pass
        return count

    @staticmethod
    def _observacion(puntaje):
        if puntaje >= 90:
            return ('Rendimiento excepcional. Dominio completo de las técnicas evaluadas. '
                    'Se recomienda como modelo para otros cursantes.')
        elif puntaje >= 85:
            return 'Excelente desempeño en todas las categorías. Demuestra compromiso constante.'
        elif puntaje >= 75:
            return 'Buen rendimiento. Algunas áreas técnicas requieren refuerzo.'
        elif puntaje >= 65:
            return 'Rendimiento regular. Debe incrementar la frecuencia de práctica.'
        elif puntaje >= 50:
            return 'Por debajo del estándar. Requiere plan de mejora y seguimiento cercano.'
        else:
            return ('APLAZADO. No alcanzó el mínimo requerido (50 pts). '
                    'Intervención inmediata requerida.')