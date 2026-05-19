from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from .models import PersonalMilitar
from .serializers import PersonalSerializer

class PersonalListCreateView(generics.ListCreateAPIView):
    queryset = PersonalMilitar.objects.filter(estado='ACTIVO')
    serializer_class = PersonalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre', 'apellido', 'ci', 'rango']
    ordering_fields = ['apellido', 'rango', 'fecha_ingreso']

class PersonalDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = PersonalMilitar.objects.all()
    serializer_class = PersonalSerializer
    permission_classes = [IsAuthenticated]

    def perform_destroy(self, instance):
        instance.estado = 'INACTIVO'
        instance.save()