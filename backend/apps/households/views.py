from rest_framework import generics

from apps.accounts.permissions import IsBHW

from .models import Household
from .serializers import HouseholdSerializer


class HouseholdList(generics.ListCreateAPIView):
    queryset = Household.objects.all()
    serializer_class = HouseholdSerializer
    permission_classes = [IsBHW]


class HouseholdDetail(generics.RetrieveUpdateAPIView):
    queryset = Household.objects.all()
    serializer_class = HouseholdSerializer
    permission_classes = [IsBHW]