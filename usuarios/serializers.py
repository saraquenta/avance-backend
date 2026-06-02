from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import Usuario


# ── Login ────────────────────────────────────────────────────────────────────
class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Usuario o contraseña incorrectos')
        if not user.is_active:
            raise serializers.ValidationError('Usuario inactivo')
        data['user'] = user
        return data


# ── Lectura de usuario (lista, detalle) ──────────────────────────────────────
class UsuarioSerializer(serializers.ModelSerializer):
    nombre_completo    = serializers.SerializerMethodField()
    rol_display        = serializers.CharField(source='get_rol_display', read_only=True)
    disciplinas_count  = serializers.SerializerMethodField()

    class Meta:
        model  = Usuario
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'rol', 'rol_display', 'rango', 'is_active',
            'nombre_completo', 'disciplinas_count',
            'date_joined',
        ]
        read_only_fields = ['id', 'date_joined']

    def get_nombre_completo(self, obj):
        nombre = f"{obj.first_name} {obj.last_name}".strip()
        return nombre or obj.username

    def get_disciplinas_count(self, obj):
        try:
            return obj.disciplinas_asignadas.filter(activa=True).count()
        except Exception:
            return 0


# ── Creación de docente (incluye password) ───────────────────────────────────
class DocenteCreateSerializer(serializers.ModelSerializer):
    password  = serializers.CharField(write_only=True, required=True)
    password2 = serializers.CharField(write_only=True, required=True, label='Confirmar contraseña')

    class Meta:
        model  = Usuario
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'rol', 'rango', 'password', 'password2',
        ]

    def validate_username(self, value):
        if Usuario.objects.filter(username=value).exists():
            raise serializers.ValidationError('Ese nombre de usuario ya existe.')
        return value

    def validate_rol(self, value):
        permitidos = ['DOCENTE', 'INSTRUCTOR']
        if value.upper() not in permitidos:
            raise serializers.ValidationError(
                f"Solo se pueden crear usuarios con rol DOCENTE o INSTRUCTOR desde aquí."
            )
        return value.upper()

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({'password2': 'Las contraseñas no coinciden.'})
        try:
            validate_password(data['password'])
        except Exception as e:
            raise serializers.ValidationError({'password': list(e.messages)})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = Usuario(**validated_data)
        user.set_password(password)
        user.is_active = True
        user.save()
        return user


# ── Edición de docente (sin cambiar password obligatoriamente) ───────────────
class DocenteUpdateSerializer(serializers.ModelSerializer):
    password     = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password2    = serializers.CharField(write_only=True, required=False, allow_blank=True, label='Confirmar contraseña')

    class Meta:
        model  = Usuario
        fields = [
            'first_name', 'last_name', 'email',
            'rol', 'rango', 'is_active',
            'password', 'password2',
        ]

    def validate_rol(self, value):
        permitidos = ['DOCENTE', 'INSTRUCTOR']
        if value.upper() not in permitidos:
            raise serializers.ValidationError('Solo roles DOCENTE o INSTRUCTOR permitidos.')
        return value.upper()

    def validate(self, data):
        pw  = data.get('password', '')
        pw2 = data.get('password2', '')
        if pw or pw2:
            if pw != pw2:
                raise serializers.ValidationError({'password2': 'Las contraseñas no coinciden.'})
            try:
                validate_password(pw)
            except Exception as e:
                raise serializers.ValidationError({'password': list(e.messages)})
        return data

    def update(self, instance, validated_data):
        password  = validated_data.pop('password', None)
        validated_data.pop('password2', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance