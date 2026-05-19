# actividades/views.py
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from .models import Actividad, Anuncio, Horario
from .serializers import ActividadSerializer, AnuncioSerializer, HorarioSerializer


class ActividadListCreateView(generics.ListCreateAPIView):
    queryset = Actividad.objects.select_related('disciplina', 'instructor_responsable').all()
    serializer_class = ActividadSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['titulo', 'tipo', 'estado']


class ActividadDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Actividad.objects.all()
    serializer_class = ActividadSerializer
    permission_classes = [IsAuthenticated]


class AnuncioListCreateView(generics.ListCreateAPIView):
    queryset = Anuncio.objects.all()
    serializer_class = AnuncioSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user)


class AnuncioDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Anuncio.objects.all()
    serializer_class = AnuncioSerializer
    permission_classes = [IsAuthenticated]


class HorarioListCreateView(generics.ListCreateAPIView):
    queryset = Horario.objects.select_related('disciplina', 'instructor').all()
    serializer_class = HorarioSerializer
    permission_classes = [IsAuthenticated]


class HorarioDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Horario.objects.all()
    serializer_class = HorarioSerializer
    permission_classes = [IsAuthenticated]