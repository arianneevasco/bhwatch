from rest_framework import generics
from rest_framework.exceptions import ValidationError
from django.shortcuts import get_object_or_404

from apps.accounts.permissions import IsBHW

from .models import Resident
from .serializers import (HealthConditionSerializer, LifestyleSerializer,
                          ResidentSerializer)


class ResidentList(generics.ListCreateAPIView):
    serializer_class = ResidentSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        residents = Resident.objects.all()
        household = self.request.query_params.get("household")
        if household:
            if not household.isdigit():
                raise ValidationError({"household": "Must be a number."})
            residents = residents.filter(household_id=household)
        return residents


class ResidentDetail(generics.RetrieveUpdateAPIView):
    queryset = Resident.objects.all()
    serializer_class = ResidentSerializer
    permission_classes = [IsBHW]


class ResidentRecordList(generics.ListCreateAPIView):
    permission_classes = [IsBHW]

    def get_resident(self):
        return get_object_or_404(Resident, pk=self.kwargs["pk"])

    def get_queryset(self):
        model = self.serializer_class.Meta.model
        return model.objects.filter(resident=self.get_resident())

    def perform_create(self, serializer):
        serializer.save(resident=self.get_resident(), recorded_by=self.request.user)


class ConditionList(ResidentRecordList):
    serializer_class = HealthConditionSerializer


class LifestyleList(ResidentRecordList):
    serializer_class = LifestyleSerializer