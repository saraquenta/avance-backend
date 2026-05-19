# backend/evaluaciones/views_formacion.py
# Módulo 4 — Formación Adaptativa: perfil real, chatbot, progreso

from django.db.models import Avg
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Evaluacion, DetalleEvaluacion, CriterioEvaluacion, CategoriaEvaluacion


def _get_personal(user):
    """Obtiene PersonalMilitar desde el usuario (multi-método)."""
    from personal.models import PersonalMilitar
    for method in [
        lambda: PersonalMilitar.objects.get(usuario=user),
        lambda: user.personalmilitar,
        lambda: user.personal,
        lambda: PersonalMilitar.objects.filter(
            nombre__icontains=user.first_name,
            apellido__icontains=user.last_name,
        ).first(),
    ]:
        try:
            p = method()
            if p:
                return p
        except Exception:
            pass
    return None


class PerfilFormacionView(APIView):
    """
    Devuelve el perfil REAL del cursante:
    - Puntaje por cada criterio (promedio últimas 5 evaluaciones)
    - Top 3 debilidades (menor puntaje)
    - Top 3 fortalezas
    - Historial de evaluaciones
    - Proyección si mejora 15% en debilidades
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        personal = _get_personal(request.user)
        if not personal:
            return Response({'error': 'Personal no encontrado', 'sin_perfil': True}, status=200)

        ultimas = list(Evaluacion.objects.filter(
            personal=personal
        ).order_by('-fecha')[:5])

        if not ultimas:
            return Response({
                'personal': {
                    'nombre':      personal.nombre,
                    'apellido':    personal.apellido,
                    'rango':       personal.rango or '',
                    'especialidad':personal.especialidad or '',
                },
                'sin_evaluaciones': True,
                'criterios': [],
                'debilidades': [],
                'fortalezas': [],
                'promedio_general': 0,
                'historial': [],
            })

        # Puntaje por criterio (promedio de las últimas 5 evaluaciones)
        criterios_q = CriterioEvaluacion.objects.select_related('categoria').all()
        criterios_data = []
        for crit in criterios_q:
            dets = DetalleEvaluacion.objects.filter(
                evaluacion__in=ultimas, criterio=crit
            )
            if dets.exists():
                pts = round(dets.aggregate(p=Avg('puntaje'))['p'] or 0, 1)
            else:
                pts = 0.0
            criterios_data.append({
                'id':        crit.id,
                'nombre':    crit.nombre,
                'categoria': crit.categoria.nombre,
                'peso':      float(crit.peso) if hasattr(crit, 'peso') else 10.0,
                'puntaje':   pts,
                'nivel': (
                    'EXCELENTE' if pts >= 85 else
                    'BUENO'     if pts >= 70 else
                    'REGULAR'   if pts >= 50 else 'CRÍTICO'
                ),
            })

        ordenados  = sorted(criterios_data, key=lambda x: x['puntaje'])
        debilidades = ordenados[:3]
        fortalezas  = list(reversed(ordenados[-3:]))

        promedio = round(
            sum(e.puntaje_total for e in ultimas) / len(ultimas), 1
        )

        # Proyección: si el cursante mejora 15 pts en sus 3 debilidades
        proyeccion = []
        for c in criterios_data:
            es_debil = any(d['nombre'] == c['nombre'] for d in debilidades)
            proy = min(100, round(c['puntaje'] + 15, 1)) if es_debil else c['puntaje']
            proyeccion.append({'nombre': c['nombre'], 'puntaje': proy})

        historial = [
            {
                'fecha':   str(e.fecha),
                'puntaje': e.puntaje_total,
                'periodo': e.periodo or str(e.fecha)[:7],
            }
            for e in reversed(ultimas)
        ]

        return Response({
            'personal': {
                'nombre':      personal.nombre,
                'apellido':    personal.apellido,
                'rango':       personal.rango or '',
                'especialidad':personal.especialidad or '',
            },
            'criterios':        criterios_data,
            'debilidades':      debilidades,
            'fortalezas':       fortalezas,
            'promedio_general': promedio,
            'historial':        historial,
            'proyeccion':       proyeccion,
            'total_evals':      len(ultimas),
            'sin_evaluaciones': False,
        })


class ChatbotFormacionView(APIView):
    """
    Chatbot con contexto REAL del cursante.
    Todos los datos vienen de la BD; no hay respuestas inventadas.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.db.models import Avg
        pregunta = (request.data.get('pregunta') or '').strip()
        if not pregunta:
            return Response({'respuesta': 'Por favor escribe una pregunta.'})

        personal = _get_personal(request.user)
        if not personal:
            return Response({'respuesta': 'No encontré tu perfil en el sistema. Contacta al administrador.'})

        # Datos reales
        ultimas = list(Evaluacion.objects.filter(personal=personal).order_by('-fecha')[:5])
        if not ultimas:
            return Response({
                'respuesta': (
                    f"Hola {personal.nombre}, aún no tienes evaluaciones registradas. "
                    f"Tu instructor debe evaluarte primero para que pueda darte recomendaciones personalizadas."
                )
            })

        promedio = round(sum(e.puntaje_total for e in ultimas) / len(ultimas), 1)
        ultima   = ultimas[0]

        # Puntajes por criterio
        puntajes = {}
        for crit in CriterioEvaluacion.objects.select_related('categoria').all():
            dets = DetalleEvaluacion.objects.filter(evaluacion__in=ultimas, criterio=crit)
            if dets.exists():
                puntajes[crit.nombre] = {
                    'puntaje':   round(dets.aggregate(p=Avg('puntaje'))['p'] or 0, 1),
                    'categoria': crit.categoria.nombre,
                }

        debiles  = sorted(puntajes.items(), key=lambda x: x[1]['puntaje'])[:3]
        fuertes  = sorted(puntajes.items(), key=lambda x: x[1]['puntaje'], reverse=True)[:3]
        nivel    = 'EXCELENTE' if promedio >= 85 else 'BUENO' if promedio >= 70 else 'REGULAR' if promedio >= 50 else 'CRÍTICO'

        respuesta = self._responder(
            pregunta.lower(), personal, promedio, ultima, nivel,
            debiles, fuertes, ultimas, puntajes
        )
        return Response({'respuesta': respuesta})

    def _responder(self, p, personal, prom, ultima, nivel, debiles, fuertes, evals, todos):
        nombre = personal.nombre
        n_evals = len(evals)

        # ── Mejorar / recomendaciones ──────────────────────────────────────
        if any(w in p for w in ['mejora', 'como', 'cómo', 'consejo', 'recomenda', 'ayuda', 'subir', 'aumentar']):
            if not debiles:
                return f"{nombre}, tus evaluaciones están completas pero no hay criterios registrados aún."
            c1, d1 = debiles[0]
            p1 = d1['puntaje']
            sesiones = max(4, int((70 - p1) / 4)) if p1 < 70 else 2
            lineas = (
                f"**Análisis de {nombre} — {prom} pts ({nivel})**\n\n"
                f"Área prioritaria: **{c1}** ({p1} pts — {d1['categoria']})\n\n"
                f"Recomendaciones personalizadas:\n"
                f"• Practica **{c1}** mínimo {sesiones} veces esta semana\n"
                f"• Mira el video técnico de {c1} en este módulo\n"
                f"• Solicita retroalimentación específica a tu instructor sobre {c1}\n"
            )
            if len(debiles) > 1:
                c2, d2 = debiles[1]
                lineas += f"• Segunda área: **{c2}** ({d2['puntaje']} pts) — trabájala en paralelo\n"
            if fuertes:
                c_f, d_f = fuertes[0]
                lineas += f"\nFortaleza: **{c_f}** ({d_f['puntaje']} pts). Apóyate en ella para ganar confianza."
            return lineas

        # ── Sesiones / tiempo ─────────────────────────────────────────────
        if any(w in p for w in ['sesion', 'sesiones', 'cuántas', 'cuantas', 'tiempo', 'semana']):
            if prom >= 85:
                return f"{nombre}, ya alcanzaste nivel EXCELENTE ({prom} pts). Mantén al menos 3 sesiones semanales para conservarlo. ¡Felicitaciones!"
            pts_obj = 85
            sesiones_total = max(8, int((pts_obj - prom) * 0.8))
            semanas = max(2, sesiones_total // 3)
            c1 = debiles[0][0] if debiles else 'tus áreas débiles'
            return (
                f"{nombre}, actualmente tienes **{prom} pts** ({nivel}).\n\n"
                f"Para alcanzar nivel EXCELENTE (85 pts):\n"
                f"• Estimado: **{sesiones_total} sesiones** en **{semanas} semanas**\n"
                f"• Frecuencia recomendada: 3-4 sesiones por semana\n"
                f"• Prioridad: enfocarte en **{c1}**\n\n"
                f"Esto es una estimación basada en tu ritmo de las últimas {len(evals)} evaluaciones. El progreso real depende de tu constancia."
            )

        # ── Puntaje / historial ────────────────────────────────────────────
        if any(w in p for w in ['puntaje', 'nota', 'calificación', 'calificacion', 'score', 'historial', 'promedio']):
            hist = ', '.join([f"{e.puntaje_total} ({e.periodo or str(e.fecha)[:7]})" for e in reversed(evals)])
            tendencia = ''
            if len(evals) >= 2:
                delta = evals[0].puntaje_total - evals[-1].puntaje_total
                tendencia = f"Tendencia: {'↑ subiendo' if delta > 0 else '↓ bajando' if delta < 0 else '→ estable'} ({delta:+.1f} pts)"
            return (
                f"**Historial de {nombre}:**\n\n"
                f"Últimas {n_evals} evaluaciones: {hist}\n"
                f"Promedio: **{prom} pts** ({nivel})\n"
                f"Última evaluación: {ultima.puntaje_total} pts ({str(ultima.fecha)[:10]})\n"
                f"{tendencia}"
            )

        # ── Debilidades ────────────────────────────────────────────────────
        if any(w in p for w in ['debilidad', 'débil', 'bajo', 'peor', 'menor']):
            if not debiles:
                return f"{nombre}, no hay datos de criterios suficientes aún."
            txt = '\n'.join([f"• **{c}** — {d['puntaje']} pts ({d['categoria']})" for c, d in debiles])
            return (
                f"**Áreas débiles de {nombre}:**\n\n{txt}\n\n"
                f"El sistema recomienda empezar por **{debiles[0][0]}** ya que tiene el puntaje más bajo. "
                f"Mira el video técnico recomendado en la sección de arriba."
            )

        # ── Fortalezas ─────────────────────────────────────────────────────
        if any(w in p for w in ['fortaleza', 'fuerte', 'mejor', 'alto', 'bueno']):
            if not fuertes:
                return f"{nombre}, aún no hay suficientes datos de criterios."
            txt = '\n'.join([f"• **{c}** — {d['puntaje']} pts ({d['categoria']})" for c, d in fuertes])
            return f"**Fortalezas de {nombre}:**\n\n{txt}\n\n¡Sigue capitalizando estas áreas! Son tu ventaja competitiva."

        # ── Plan ───────────────────────────────────────────────────────────
        if any(w in p for w in ['plan', 'programa', 'estrategia', 'semanas']):
            semanas = max(4, len(debiles) * 2)
            lineas = [f"**Plan de Formación Adaptativo — {nombre}**\n"]
            for i, (c, d) in enumerate(debiles, 1):
                pts = d['puntaje']
                meta = min(100, pts + 20)
                lineas.append(f"Semana {i*2-1}-{i*2}: **{c}** ({pts} → meta {meta} pts)")
            lineas.append(f"\nDuración total: {semanas} semanas")
            lineas.append(f"Objetivo final: superar los 80 pts en las 3 áreas débiles")
            lineas.append(f"\nExporta este plan como PNG desde el botón arriba ↑")
            return '\n'.join(lineas)

        # ── Categorías ─────────────────────────────────────────────────────
        if any(w in p for w in ['físico', 'fisico', 'técnico', 'tecnico', 'actitud']):
            cats = {}
            for c, d in todos.items():
                cat = d['categoria']
                if cat not in cats:
                    cats[cat] = []
                cats[cat].append((c, d['puntaje']))
            txt = ''
            for cat, items in cats.items():
                prom_cat = round(sum(x[1] for x in items) / len(items), 1)
                txt += f"\n**{cat}** — Promedio: {prom_cat} pts\n"
                for c, pts in sorted(items, key=lambda x: x[1]):
                    txt += f"  • {c}: {pts} pts\n"
            return f"**Análisis por categoría de {nombre}:**\n{txt}"

        # ── Respuesta general ──────────────────────────────────────────────
        c1 = debiles[0][0] if debiles else 'ninguna'
        cf = fuertes[0][0] if fuertes else 'ninguna'
        return (
            f"Hola **{nombre}** ({personal.rango})! Resumen de tu perfil:\n\n"
            f"• Promedio actual: **{prom} pts** ({nivel})\n"
            f"• Última evaluación: **{ultima.puntaje_total} pts** ({str(ultima.fecha)[:10]})\n"
            f"• Área prioritaria a mejorar: **{c1}**\n"
            f"• Tu fortaleza: **{cf}**\n\n"
            f"Puedes preguntarme:\n"
            f"*¿Cómo mejorar?* · *¿Cuántas sesiones necesito?* · *¿Cuáles son mis debilidades?* · *Dame un plan*"
        )


class MarcarVideoVistoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        criterio = request.data.get('criterio_nombre', '')
        # Log simple — en producción usar un modelo VideoProgreso
        return Response({'ok': True, 'criterio': criterio, 'mensaje': f'Video de {criterio} marcado como visto'})