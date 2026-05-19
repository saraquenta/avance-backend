from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
from datetime import date

VERDE       = colors.HexColor('#15803d')
VERDE_CLARO = colors.HexColor('#dcfce7')
AZUL        = colors.HexColor('#1e3a5f')
GRIS        = colors.HexColor('#f8fafc')
GRIS_MED    = colors.HexColor('#64748b')

def get_nivel(p):
    if p >= 85:   return ('EXCELENTE', colors.HexColor('#15803d'))
    elif p >= 70: return ('BUENO',     colors.HexColor('#1d4ed8'))
    elif p >= 50: return ('REGULAR',   colors.HexColor('#a16207'))
    return ('CRITICO', colors.HexColor('#dc2626'))

def reporte_individual(personal, evaluaciones):
    buffer = BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=A4,
                               topMargin=2*cm, bottomMargin=2*cm,
                               leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    story  = []

    titulo = ParagraphStyle('titulo', fontSize=16, textColor=AZUL,
                             alignment=TA_CENTER, spaceAfter=4, fontName='Helvetica-Bold')
    subtit = ParagraphStyle('subtit', fontSize=10, textColor=GRIS_MED,
                             alignment=TA_CENTER, spaceAfter=2)
    seccion = ParagraphStyle('sec', fontSize=11, textColor=AZUL,
                              fontName='Helvetica-Bold', spaceBefore=12, spaceAfter=4)
    normal  = ParagraphStyle('norm', fontSize=9, textColor=colors.HexColor('#374151'), spaceAfter=3)

    story.append(Paragraph('SISTEMA DE EVALUACION DE DESEMPENO MILITAR', titulo))
    story.append(Paragraph('Unidad de Artes Marciales del Ejercito de Bolivia', subtit))
    story.append(Paragraph('CNL. Eulogio Ruiz Paz', subtit))
    story.append(HRFlowable(width='100%', thickness=2, color=VERDE, spaceAfter=12))

    story.append(Paragraph('DATOS DEL PERSONAL', seccion))
    datos = [
        ['Nombre Completo:', f'{personal.apellido} {personal.nombre}'],
        ['Rango:',           personal.rango.replace('_',' ')],
        ['Especialidad:',    personal.especialidad.replace('_',' ')],
        ['C.I.:',            personal.ci],
        ['Fecha de Ingreso:',str(personal.fecha_ingreso)],
        ['Estado:',          personal.estado],
    ]
    t = Table(datos, colWidths=[4.5*cm, 12*cm])
    t.setStyle(TableStyle([
        ('FONTNAME',  (0,0),(-1,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0),(-1,-1), 9),
        ('FONTNAME',  (0,0),(0,-1),  'Helvetica-Bold'),
        ('TEXTCOLOR', (0,0),(0,-1),  AZUL),
        ('ROWBACKGROUNDS', (0,0),(-1,-1), [colors.white, GRIS]),
        ('GRID',      (0,0),(-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING',   (0,0),(-1,-1), 5),
    ]))
    story.append(t)

    if evaluaciones:
        story.append(Paragraph('HISTORIAL DE EVALUACIONES', seccion))
        headers = ['Periodo', 'Fecha', 'Puntaje Total', 'Nivel', 'Evaluador']
        rows    = [headers]
        for ev in evaluaciones:
            nivel, _ = get_nivel(ev.puntaje_total)
            rows.append([
                ev.periodo, str(ev.fecha),
                str(ev.puntaje_total), nivel,
                ev.evaluador.get_full_name() if ev.evaluador else 'N/A'
            ])
        t2 = Table(rows, colWidths=[4.5*cm, 2.5*cm, 3*cm, 3*cm, 4*cm])
        t2.setStyle(TableStyle([
            ('BACKGROUND',  (0,0),(-1,0),  AZUL),
            ('TEXTCOLOR',   (0,0),(-1,0),  colors.white),
            ('FONTNAME',    (0,0),(-1,0),  'Helvetica-Bold'),
            ('FONTNAME',    (0,1),(-1,-1), 'Helvetica'),
            ('FONTSIZE',    (0,0),(-1,-1), 8),
            ('ROWBACKGROUNDS', (0,1),(-1,-1), [colors.white, GRIS]),
            ('GRID',        (0,0),(-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING',     (0,0),(-1,-1), 5),
            ('ALIGN',       (2,0),(3,-1),  'CENTER'),
        ]))
        story.append(t2)

        ultima = evaluaciones[0]
        nivel_txt, nivel_color = get_nivel(ultima.puntaje_total)
        story.append(Spacer(1, 0.5*cm))
        story.append(Paragraph('ULTIMA EVALUACION - DETALLE POR CRITERIO', seccion))
        if ultima.detalles.exists():
            det_headers = ['Categoria', 'Criterio', 'Puntaje', 'Nivel']
            det_rows    = [det_headers]
            for d in ultima.detalles.select_related('criterio__categoria').all():
                nv, _ = get_nivel(d.puntaje)
                det_rows.append([
                    d.criterio.categoria.nombre,
                    d.criterio.nombre,
                    str(d.puntaje), nv
                ])
            t3 = Table(det_rows, colWidths=[5*cm, 5*cm, 2.5*cm, 4*cm])
            t3.setStyle(TableStyle([
                ('BACKGROUND',  (0,0),(-1,0),  VERDE),
                ('TEXTCOLOR',   (0,0),(-1,0),  colors.white),
                ('FONTNAME',    (0,0),(-1,0),  'Helvetica-Bold'),
                ('FONTNAME',    (0,1),(-1,-1), 'Helvetica'),
                ('FONTSIZE',    (0,0),(-1,-1), 8),
                ('ROWBACKGROUNDS', (0,1),(-1,-1), [colors.white, VERDE_CLARO]),
                ('GRID',        (0,0),(-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('PADDING',     (0,0),(-1,-1), 5),
                ('ALIGN',       (2,0),(3,-1),  'CENTER'),
            ]))
            story.append(t3)

    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width='100%', thickness=1, color=GRIS_MED))
    story.append(Paragraph(f'Generado el {date.today()} | Sistema de Evaluacion Militar - UNIFRANZ', subtit))

    doc.build(story)
    buffer.seek(0)
    return buffer


def reporte_general(personal_list, evaluaciones_list):
    buffer = BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=A4,
                               topMargin=2*cm, bottomMargin=2*cm,
                               leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    story  = []

    titulo  = ParagraphStyle('t', fontSize=15, textColor=AZUL, alignment=TA_CENTER, fontName='Helvetica-Bold', spaceAfter=4)
    subtit  = ParagraphStyle('s', fontSize=9,  textColor=GRIS_MED, alignment=TA_CENTER, spaceAfter=2)
    seccion = ParagraphStyle('sec', fontSize=11, textColor=AZUL, fontName='Helvetica-Bold', spaceBefore=12, spaceAfter=4)

    story.append(Paragraph('REPORTE GENERAL DE LA UNIDAD', titulo))
    story.append(Paragraph('Unidad de Artes Marciales del Ejercito de Bolivia - CNL. Eulogio Ruiz Paz', subtit))
    story.append(HRFlowable(width='100%', thickness=2, color=VERDE, spaceAfter=12))

    niveles = {'EXCELENTE': 0, 'BUENO': 0, 'REGULAR': 0, 'CRITICO': 0}
    for ev in evaluaciones_list:
        n, _ = get_nivel(ev.puntaje_total)
        niveles[n] += 1

    total_ev = len(evaluaciones_list)
    promedio = round(sum(e.puntaje_total for e in evaluaciones_list) / total_ev, 1) if total_ev else 0

    story.append(Paragraph('RESUMEN EJECUTIVO', seccion))
    resumen = [
        ['Total Personal Activo:', str(len(personal_list))],
        ['Total Evaluaciones:',    str(total_ev)],
        ['Promedio General:',      str(promedio)],
        ['Excelente (85-100):',    str(niveles['EXCELENTE'])],
        ['Bueno (70-84):',         str(niveles['BUENO'])],
        ['Regular (50-69):',       str(niveles['REGULAR'])],
        ['Critico (0-49):',        str(niveles['CRITICO'])],
    ]
    t = Table(resumen, colWidths=[5*cm, 4*cm])
    t.setStyle(TableStyle([
        ('FONTNAME',  (0,0),(-1,-1), 'Helvetica'),
        ('FONTSIZE',  (0,0),(-1,-1), 9),
        ('FONTNAME',  (0,0),(0,-1),  'Helvetica-Bold'),
        ('TEXTCOLOR', (0,0),(0,-1),  AZUL),
        ('ROWBACKGROUNDS', (0,0),(-1,-1), [colors.white, GRIS]),
        ('GRID',      (0,0),(-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING',   (0,0),(-1,-1), 5),
    ]))
    story.append(t)

    story.append(Paragraph('RANKING DE PERSONAL', seccion))
    from django.db.models import Avg
    ranking_data = []
    for p in personal_list:
        evs = [e for e in evaluaciones_list if e.personal_id == p.id]
        if evs:
            avg = round(sum(e.puntaje_total for e in evs) / len(evs), 1)
            ranking_data.append((p, avg))
    ranking_data.sort(key=lambda x: x[1], reverse=True)

    rank_headers = ['#', 'Personal', 'Rango', 'Especialidad', 'Promedio', 'Nivel']
    rank_rows    = [rank_headers]
    for i, (p, avg) in enumerate(ranking_data, 1):
        nivel, _ = get_nivel(avg)
        rank_rows.append([
            str(i),
            f'{p.apellido} {p.nombre}',
            p.rango.replace('_',' '),
            p.especialidad.replace('_',' '),
            str(avg), nivel
        ])
    t2 = Table(rank_rows, colWidths=[0.8*cm, 4.5*cm, 3*cm, 3.5*cm, 2.2*cm, 3*cm])
    t2.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(-1,0),  AZUL),
        ('TEXTCOLOR',   (0,0),(-1,0),  colors.white),
        ('FONTNAME',    (0,0),(-1,0),  'Helvetica-Bold'),
        ('FONTNAME',    (0,1),(-1,-1), 'Helvetica'),
        ('FONTSIZE',    (0,0),(-1,-1), 8),
        ('ROWBACKGROUNDS', (0,1),(-1,-1), [colors.white, GRIS]),
        ('GRID',        (0,0),(-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING',     (0,0),(-1,-1), 4),
        ('ALIGN',       (0,0),(0,-1),  'CENTER'),
        ('ALIGN',       (4,0),(5,-1),  'CENTER'),
    ]))
    story.append(t2)

    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width='100%', thickness=1, color=GRIS_MED))
    story.append(Paragraph(f'Generado el {date.today()} | Sistema de Evaluacion Militar - UNIFRANZ', subtit))

    doc.build(story)
    buffer.seek(0)
    return buffer