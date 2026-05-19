# backend/usuarios/management/commands/vincular_cursantes.py
# Vincula PersonalMilitar con Usuario CURSANTE por nombre/apellido
# USO: python manage.py vincular_cursantes

import unicodedata
from django.core.management.base import BaseCommand


def normalizar(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').strip()


class Command(BaseCommand):
    help = 'Vincula PersonalMilitar con Usuario CURSANTE por coincidencia de nombre/apellido'

    def handle(self, *args, **options):
        from personal.models import PersonalMilitar
        from usuarios.models import Usuario

        cursantes = Usuario.objects.filter(rol='CURSANTE')
        self.stdout.write(f'\n👥 Usuarios CURSANTE encontrados: {cursantes.count()}\n')
        self.stdout.write('─' * 70)

        vinculados = 0
        no_encontrados = 0

        for u in cursantes:
            # Detectar cómo está la relación (FK en PersonalMilitar o en Usuario)
            personal = None

            # Método 1: FK usuario en PersonalMilitar
            try:
                personal = PersonalMilitar.objects.get(usuario=u)
                self.stdout.write(f'   ✅ Ya vinculado (FK): {u.username} → {personal}')
                vinculados += 1
                continue
            except Exception:
                pass

            # Método 2: relación inversa (FK personal en Usuario)
            try:
                personal = u.personalmilitar
                self.stdout.write(f'   ✅ Ya vinculado (reverse): {u.username} → {personal}')
                vinculados += 1
                continue
            except Exception:
                pass

            # Método 3: buscar por nombre/apellido normalizado
            nom_u = normalizar(u.first_name)
            ape_u = normalizar(u.last_name)

            candidatos = PersonalMilitar.objects.filter(estado='ACTIVO')
            match = None
            mejor_score = 0

            for p in candidatos:
                nom_p = normalizar(p.nombre or '')
                ape_p = normalizar(p.apellido or '')
                score = 0
                if nom_u and nom_p and nom_u in nom_p: score += 2
                if ape_u and ape_p and ape_u in ape_p: score += 3
                if score > mejor_score:
                    mejor_score = score
                    match = p

            if match and mejor_score >= 3:
                # Intentar vincular de todas las formas posibles
                linked = False

                # Intento A: FK en PersonalMilitar
                try:
                    match.usuario = u
                    match.save()
                    linked = True
                    self.stdout.write(self.style.SUCCESS(
                        f'   🔗 Vinculado (FK personal): {u.username} → {match.apellido} {match.nombre}'
                    ))
                except Exception as e1:
                    # Intento B: FK en Usuario
                    try:
                        # Buscar el campo FK en Usuario que apunta a PersonalMilitar
                        for field in u._meta.get_fields():
                            fname = field.name
                            if 'personal' in fname.lower() or 'cursante' in fname.lower():
                                setattr(u, fname, match)
                                u.save()
                                linked = True
                                self.stdout.write(self.style.SUCCESS(
                                    f'   🔗 Vinculado (FK user.{fname}): {u.username} → {match}'
                                ))
                                break
                    except Exception as e2:
                        self.stdout.write(self.style.ERROR(
                            f'   ❌ No pudo vincular {u.username}: {e1} / {e2}'
                        ))

                if linked:
                    vinculados += 1
            else:
                self.stdout.write(self.style.WARNING(
                    f'   ⚠️  No se encontró personal para: {u.username} ({u.last_name} {u.first_name})'
                ))
                no_encontrados += 1

        self.stdout.write('─' * 70)
        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Vinculados  : {vinculados}\n'
            f'⚠️  Sin match   : {no_encontrados}\n'
        ))

        # Mostrar estado final
        self.stdout.write('\n═══ ESTADO FINAL ══════════════════════════════')
        for p in PersonalMilitar.objects.filter(estado='ACTIVO').order_by('apellido'):
            try:
                u = p.usuario
                self.stdout.write(f'   ✓ {p.apellido} {p.nombre} → {u.username}')
            except Exception:
                self.stdout.write(f'   ✗ {p.apellido} {p.nombre} → sin usuario')