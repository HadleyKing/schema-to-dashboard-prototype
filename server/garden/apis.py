from rest_framework import viewsets

from garden.models import Amendment, Disease, Rose
from garden.permissions import ReadOnlyOrAuthenticated
from garden.serializers import AmendmentSerializer, DiseaseSerializer, RoseSerializer


class RoseViewSet(viewsets.ModelViewSet):
    queryset = Rose.objects.prefetch_related("amendments", "diseases")
    serializer_class = RoseSerializer
    permission_classes = [ReadOnlyOrAuthenticated]


class AmendmentViewSet(viewsets.ModelViewSet):
    queryset = Amendment.objects.select_related("rose")
    serializer_class = AmendmentSerializer
    permission_classes = [ReadOnlyOrAuthenticated]


class DiseaseViewSet(viewsets.ModelViewSet):
    queryset = Disease.objects.select_related("rose").prefetch_related("amendments")
    serializer_class = DiseaseSerializer
    permission_classes = [ReadOnlyOrAuthenticated]
