from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    LoginSerializer,
    UsuarioSerializer,
    DocenteCreateSerializer,
    DocenteUpdateSerializer,
)
from .models import Usuario


def get_rol(user):
    return getattr(user, 'rol', '').upper()


# ── Auth ─────────────────────────────────────────────────────────────────────

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response({
            'access':   str(refresh.access_token),
            'refresh':  str(refresh),
            'rol':      user.rol,
            'nombre':   user.get_full_name() or user.username,
            'username': user.username,
        })


class LogoutView(APIView):
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response({'mensaje': 'Sesión cerrada correctamente'})
        except Exception:
            return Response({'error': 'Token inválido'}, status=400)


# ── Gestión de Docentes (solo Comandante) ─────────────────────────────────────

class GestionDocentesView(APIView):
    """
    GET  /api/usuarios/docentes/        → lista todos los docentes/instructores
    POST /api/usuarios/docentes/        → crea un nuevo docente
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if get_rol(request.user) != 'COMANDANTE':
            return Response({'error': 'Sin permiso.'}, status=403)

        docentes = Usuario.objects.filter(
            rol__in=['DOCENTE', 'INSTRUCTOR', 'docente', 'instructor'],
            is_active=True
        ).order_by('first_name', 'last_name')

        return Response(UsuarioSerializer(docentes, many=True).data)

    def post(self, request):
        if get_rol(request.user) != 'COMANDANTE':
            return Response({'error': 'Solo el Comandante puede crear docentes.'}, status=403)

        ser = DocenteCreateSerializer(data=request.data)
        if ser.is_valid():
            docente = ser.save()
            return Response(UsuarioSerializer(docente).data, status=201)
        return Response(ser.errors, status=400)


class GestionDocenteDetailView(APIView):
    """
    GET    /api/usuarios/docentes/<id>/  → detalle del docente
    PATCH  /api/usuarios/docentes/<id>/  → editar datos / cambiar contraseña
    DELETE /api/usuarios/docentes/<id>/  → desactivar (no borra de la BD)
    """
    permission_classes = [IsAuthenticated]

    def _get_docente(self, pk):
        try:
            return Usuario.objects.get(pk=pk, rol__in=['DOCENTE','INSTRUCTOR','docente','instructor'])
        except Usuario.DoesNotExist:
            return None

    def get(self, request, pk):
        if get_rol(request.user) != 'COMANDANTE':
            return Response({'error': 'Sin permiso.'}, status=403)
        d = self._get_docente(pk)
        if not d:
            return Response({'error': 'Docente no encontrado.'}, status=404)
        return Response(UsuarioSerializer(d).data)

    def patch(self, request, pk):
        if get_rol(request.user) != 'COMANDANTE':
            return Response({'error': 'Sin permiso.'}, status=403)
        d = self._get_docente(pk)
        if not d:
            return Response({'error': 'Docente no encontrado.'}, status=404)

        ser = DocenteUpdateSerializer(d, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(UsuarioSerializer(d).data)
        return Response(ser.errors, status=400)

    def delete(self, request, pk):
        if get_rol(request.user) != 'COMANDANTE':
            return Response({'error': 'Sin permiso.'}, status=403)
        d = self._get_docente(pk)
        if not d:
            return Response({'error': 'Docente no encontrado.'}, status=404)

        d.is_active = False
        d.save()
        return Response({'ok': True, 'mensaje': f'Docente {d.username} desactivado.'})