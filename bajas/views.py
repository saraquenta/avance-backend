from rest_framework import generics, filters, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Baja
from .serializers import BajaSerializer

class BajaListCreateView(generics.ListCreateAPIView):
    # Habilitamos el queryset y el serializer
    queryset = Baja.objects.select_related('cursante', 'aprobado_por').all()
    serializer_class = BajaSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['cursante__nombre', 'cursante__apellido', 'motivo', 'estado']

class BajaDetailView(generics.RetrieveUpdateDestroyAPIView):
    # Habilitamos el queryset y el serializer
    queryset = Baja.objects.all()
    serializer_class = BajaSerializer
    permission_classes = [IsAuthenticated]

class ConfirmarBajaView(APIView):
    """Solo el personal autorizado puede confirmar bajas"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            # Buscamos la baja por su ID (pk)
            baja = Baja.objects.get(pk=pk)
            
            # Lógica para confirmar la baja
            baja.estado = 'Confirmada'
            baja.aprobado_por = request.user
            baja.save()
            
            # Actualizamos el estado del cursante en la tabla de personal
            cursante = baja.cursante
            cursante.estado = 'BAJA'
            cursante.save()
            
            return Response(
                {'mensaje': f'Baja de {cursante.nombre} {cursante.apellido} confirmada exitosamente'}, 
                status=status.HTTP_200_OK
            )
        except Baja.DoesNotExist:
            return Response(
                {'error': 'El registro de baja no existe'}, 
                status=status.HTTP_404_NOT_FOUND
            )