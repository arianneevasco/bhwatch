from rest_framework import generics
from rest_framework.exceptions import ValidationError

from apps.accounts.permissions import IsBHW

from .models import Resident
from .serializers import ResidentSerializer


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