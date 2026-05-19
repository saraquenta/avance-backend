# backend/usuarios/management/commands/crear_docente.py
#
# Crea un usuario con rol DOCENTE listo para usar.
#
# USO:
#   python manage.py crear_docente
#   python manage.py crear_docente --username docente2 --password MiClave2025 --nombre "Pedro Mamani"
#
# Por defecto crea:
#   username : docente_eame
#   password : Docente2025!
#   nombre   : Docente EAME

from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Crea un usuario con rol DOCENTE para registrar evaluaciones'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='docente_eame',
                            help='Nombre de usuario (default: docente_eame)')
        parser.add_argument('--password', default='Docente2025!',
                            help='Contraseña (default: Docente2025!)')
        parser.add_argument('--nombre',   default='Docente EAME',
                            help='Nombre completo (default: Docente EAME)')
        parser.add_argument('--email',    default='docente@eame.bo',
                            help='Correo electrónico')

    def handle(self, *args, **options):
        from usuarios.models import Usuario

        username = options['username']
        password = options['password']
        nombre   = options['nombre'].strip()
        email    = options['email']

        # Separar nombre y apellido
        partes   = nombre.split()
        apellido = partes[0] if partes else 'Docente'
        first    = ' '.join(partes[1:]) if len(partes) > 1 else 'EAME'

        if Usuario.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(
                f'⚠️  El usuario "{username}" ya existe. '
                f'Usa --username para elegir otro nombre.'
            ))
            user = Usuario.objects.get(username=username)
            self.stdout.write(f'   Rol actual: {user.rol}')
            if user.rol != 'DOCENTE':
                user.rol = 'DOCENTE'
                user.save()
                self.stdout.write(self.style.SUCCESS('   ✅ Rol actualizado a DOCENTE'))
            return

        with transaction.atomic():
            user = Usuario.objects.create_user(
                username   = username,
                password   = password,
                email      = email,
                first_name = first,
                last_name  = apellido,
                rol        = 'DOCENTE',
                is_staff   = False,
                is_active  = True,
            )

        self.stdout.write('\n' + '═' * 50)
        self.stdout.write(self.style.SUCCESS('✅ USUARIO DOCENTE CREADO'))
        self.stdout.write('═' * 50)
        self.stdout.write(f'   Usuario   : {user.username}')
        self.stdout.write(f'   Contraseña: {password}')
        self.stdout.write(f'   Nombre    : {user.last_name} {user.first_name}')
        self.stdout.write(f'   Email     : {user.email}')
        self.stdout.write(f'   Rol       : {user.rol}')
        self.stdout.write(f'   Puede evaluar: {user.puede_evaluar}')
        self.stdout.write('═' * 50)
        self.stdout.write('')
        self.stdout.write('👉 Ingresar al sistema con:')
        self.stdout.write(f'   URL      : http://localhost:5173/login')
        self.stdout.write(f'   Usuario  : {user.username}')
        self.stdout.write(f'   Password : {password}')
        self.stdout.write('')
        self.stdout.write('   El rol DOCENTE puede:')
        self.stdout.write('   ✅ Registrar evaluaciones (/evaluaciones)')
        self.stdout.write('   ✅ Ver el historial de evaluaciones')
        self.stdout.write('   ❌ No puede gestionar personal ni bajas')