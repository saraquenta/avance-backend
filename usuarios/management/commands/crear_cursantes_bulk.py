# backend/usuarios/management/commands/crear_cursantes_bulk.py
import unicodedata
import random
import string
from django.core.management.base import BaseCommand
from django.db import transaction


def limpiar(s):
    return ''.join(
        c for c in unicodedata.normalize('NFD', s.lower())
        if unicodedata.category(c) != 'Mn'
    ).replace(' ', '').replace('-', '')


class Command(BaseCommand):
    help = 'Crea usuarios CURSANTE para todo el personal activo sin usuario asignado'

    def add_arguments(self, parser):
        parser.add_argument('--password-fijo', default=None)
        parser.add_argument('--reset', action='store_true')

    def _tiene_usuario(self, p):
        """Verifica si PersonalMilitar ya tiene usuario vinculado."""
        try:
            u = p.usuario
            return u is not None
        except Exception:
            return False

    def handle(self, *args, **options):
        from personal.models import PersonalMilitar
        from usuarios.models import Usuario

        personal_list = list(PersonalMilitar.objects.filter(estado='ACTIVO').order_by('id'))
        if not personal_list:
            self.stderr.write(self.style.ERROR('❌ No hay personal activo.'))
            return

        self.stdout.write(f'\n👥 Personal activo: {len(personal_list)} cursantes\n')
        self.stdout.write('─' * 65)

        creados = 0
        omitidos = 0

        for p in personal_list:
            ya_tiene = self._tiene_usuario(p)

            if ya_tiene and not options['reset']:
                try:
                    uname = p.usuario.username
                except Exception:
                    uname = '(desconocido)'
                self.stdout.write(f'   ⏭  {p.apellido} {p.nombre} → ya tiene usuario: {uname}')
                omitidos += 1
                continue

            # Generar username limpio
            apellido_base = limpiar(p.apellido.split()[0]) if p.apellido else 'cursante'
            nombre_inicial = limpiar(p.nombre[0]) if p.nombre else 'x'
            base_user = f"{nombre_inicial}{apellido_base}"

            username = base_user
            counter = 1
            while Usuario.objects.filter(username=username).exists():
                username = f"{base_user}{counter}"
                counter += 1

            if options['password_fijo']:
                password = options['password_fijo']
            else:
                sufijo = ''.join(random.choices(string.digits, k=4))
                password = f"Eame{sufijo}!"

            try:
                with transaction.atomic():
                    # Reset: desvincular usuario anterior
                    if ya_tiene and options['reset']:
                        try:
                            old = p.usuario
                            if hasattr(p, 'usuario'):
                                # Desvincular según cómo esté definido el campo
                                pass  # lo manejamos borrando el usuario
                            if old.rol == 'CURSANTE':
                                old.delete()
                        except Exception:
                            pass

                    user = Usuario.objects.create_user(
                        username=username,
                        password=password,
                        email=f"{username}@eame.bo",
                        first_name=p.nombre,
                        last_name=p.apellido,
                        rol='CURSANTE',
                        is_active=True,
                    )

                    # Vincular: intentar asignar de la forma que soporte el modelo
                    try:
                        p.usuario = user
                        p.save()
                    except Exception:
                        # Si el campo está en Usuario apuntando a Personal
                        try:
                            user.personal = p
                            user.save()
                        except Exception:
                            pass

                    creados += 1
                    self.stdout.write(self.style.SUCCESS(
                        f'   ✅ {(p.rango or ""):<20} {p.apellido} {p.nombre:<18}'
                        f'  →  {username:<18}  |  {password}'
                    ))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'   ❌ Error con {p.apellido}: {e}'))

        self.stdout.write('─' * 65)
        self.stdout.write(self.style.SUCCESS(
            f'\n✅ Creados  : {creados}\n'
            f'⏭  Omitidos : {omitidos}\n\n'
            f'URL Login  : http://localhost:5173/login\n'
            f'Rol        : CURSANTE\n'
        ))