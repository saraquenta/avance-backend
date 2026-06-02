from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum

from .models import Disciplina, TareaMaterial
from .serializers import DisciplinaSerializer, TareaMaterialSerializer, DocenteSimpleSerializer
from usuarios.models import Usuario


def get_rol(user):
    """Devuelve el rol del usuario siempre en MAYÚSCULAS para comparaciones seguras."""
    return getattr(user, 'rol', '').upper()


class DisciplinaListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rol = get_rol(request.user)

        if rol in ['DOCENTE', 'INSTRUCTOR']:
            qs = Disciplina.objects.filter(
                docente_asignado=request.user,
                activa=True
            )
        else:
            qs = Disciplina.objects.filter(activa=True)

        return Response(DisciplinaSerializer(qs, many=True).data)

    def post(self, request):
        rol = get_rol(request.user)
        if rol != 'COMANDANTE':
            return Response({'error': 'Solo el Comandante puede crear disciplinas.'}, status=403)

        ser = DisciplinaSerializer(data=request.data)
        if ser.is_valid():
            disc = ser.save(creado_por=request.user)
            return Response(DisciplinaSerializer(disc).data, status=201)
        return Response(ser.errors, status=400)


class DisciplinaDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_obj(self, pk):
        try:
            return Disciplina.objects.get(pk=pk)
        except Disciplina.DoesNotExist:
            return None

    def get(self, request, pk):
        rol = get_rol(request.user)
        d = self._get_obj(pk)
        if not d:
            return Response({'error': 'No encontrado'}, status=404)
        if rol in ['DOCENTE', 'INSTRUCTOR'] and d.docente_asignado != request.user:
            return Response({'error': 'Sin permiso para ver esta disciplina.'}, status=403)
        return Response(DisciplinaSerializer(d).data)

    def patch(self, request, pk):
        rol = get_rol(request.user)
        if rol != 'COMANDANTE':
            return Response({'error': 'Solo el Comandante puede modificar disciplinas.'}, status=403)

        d = self._get_obj(pk)
        if not d:
            return Response({'error': 'No encontrado'}, status=404)

        ser = DisciplinaSerializer(d, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            d.refresh_from_db()
            return Response(DisciplinaSerializer(d).data)
        return Response(ser.errors, status=400)

    def delete(self, request, pk):
        rol = get_rol(request.user)
        if rol != 'COMANDANTE':
            return Response({'error': 'Solo el Comandante puede desactivar disciplinas.'}, status=403)

        d = self._get_obj(pk)
        if not d:
            return Response({'error': 'No encontrado'}, status=404)

        d.activa = False
        d.save()
        return Response({'ok': True})


class DocentesDisponiblesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rol = get_rol(request.user)
        if rol != 'COMANDANTE':
            return Response({'error': 'Sin permiso.'}, status=403)

        docentes = Usuario.objects.filter(
            rol__in=['DOCENTE', 'INSTRUCTOR', 'docente', 'instructor'],
            is_active=True
        ).order_by('first_name', 'last_name', 'username')

        return Response(DocenteSimpleSerializer(docentes, many=True).data)


class PesoTotalView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total = Disciplina.objects.filter(activa=True).aggregate(
            t=Sum('peso_porcentual')
        )['t'] or 0
        return Response({
            'peso_total': round(total, 2),
            'valido': abs(total - 100) < 0.01,
        })


class TareaMaterialListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rol = get_rol(request.user)
        disciplina_id = request.query_params.get('disciplina')

        if rol in ['DOCENTE', 'INSTRUCTOR']:
            qs = TareaMaterial.objects.filter(
                disciplina__docente_asignado=request.user,
                activo=True
            )
        else:
            qs = TareaMaterial.objects.filter(activo=True)

        if disciplina_id:
            qs = qs.filter(disciplina_id=disciplina_id)

        return Response(TareaMaterialSerializer(qs, many=True).data)

    def post(self, request):
        rol = get_rol(request.user)
        if rol not in ['COMANDANTE', 'DOCENTE', 'INSTRUCTOR']:
            return Response({'error': 'Sin permiso para crear materiales.'}, status=403)

        ser = TareaMaterialSerializer(data=request.data)
        if ser.is_valid():
            obj = ser.save(creado_por=request.user)
            return Response(TareaMaterialSerializer(obj).data, status=201)
        return Response(ser.errors, status=400)


class TareaMaterialDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_obj(self, pk):
        try:
            return TareaMaterial.objects.get(pk=pk)
        except TareaMaterial.DoesNotExist:
            return None

    def get(self, request, pk):
        obj = self._get_obj(pk)
        if not obj:
            return Response({'error': 'No encontrado'}, status=404)
        return Response(TareaMaterialSerializer(obj).data)

    def patch(self, request, pk):
        rol = get_rol(request.user)
        obj = self._get_obj(pk)
        if not obj:
            return Response({'error': 'No encontrado'}, status=404)
        if rol != 'COMANDANTE' and obj.creado_por != request.user:
            return Response({'error': 'Sin permiso.'}, status=403)

        ser = TareaMaterialSerializer(obj, data=request.data, partial=True)
        if ser.is_valid():
            ser.save()
            return Response(TareaMaterialSerializer(obj).data)
        return Response(ser.errors, status=400)

    def delete(self, request, pk):
        rol = get_rol(request.user)
        obj = self._get_obj(pk)
        if not obj:
            return Response({'error': 'No encontrado'}, status=404)
        if rol != 'COMANDANTE' and obj.creado_por != request.user:
            return Response({'error': 'Sin permiso.'}, status=403)

        obj.activo = False
        obj.save()
        return Response({'ok': True})