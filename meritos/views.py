from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from .models import Merito
from .serializers import MeritoSerializer

class MeritoListCreateView(generics.ListCreateAPIView):
    # Habilitamos el queryset con select_related para optimizar la consulta
    queryset = Merito.objects.select_related('cursante', 'otorgado_por').all()
    serializer_class = MeritoSerializer
    
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    # Permite buscar por nombre, apellido del militar, tipo de mérito o año
    search_fields = ['cursante__nombre', 'cursante__apellido', 'tipo_merito', 'gestion']

    def perform_create(self, serializer):
        # Asigna automáticamente al usuario actual (el que está logueado) como quien otorga el mérito
        serializer.save(otorgado_por=self.request.user)

class MeritoDetailView(generics.RetrieveUpdateDestroyAPIView):
    # Habilitamos el queryset y serializer para ver, editar o eliminar un mérito específico
    queryset = Merito.objects.all()
    serializer_class = MeritoSerializer
    permission_classes = [IsAuthenticated]