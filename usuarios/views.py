from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import LoginSerializer

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # Usamos el serializer para validar las credenciales
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.validated_data['user']
        
        # Generamos los tokens JWT
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'rol': user.rol,  # Enviamos el rol para el manejo de permisos en el frontend
            'nombre': user.get_full_name() or user.username,
            'username': user.username,
        })

class LogoutView(APIView):
    def post(self, request):
        try:
            # Obtenemos el refresh token para añadirlo a la lista negra (blacklist)
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            return Response({'mensaje': 'Sesión cerrada correctamente'})
        except Exception:
            # En caso de token inválido o expirado, retornamos un error simple
            return Response({'error': 'Token inválido'}, status=400)