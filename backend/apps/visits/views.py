from django.core.exceptions import ValidationError as RuleError
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsBHW

from .models import FollowUp, Visit
from .serializers import (FollowUpSerializer, MoveSerializer,
                          VisitOutcomeSerializer, VisitSerializer)


def by_household(queryset, request):
    household = request.query_params.get("household")
    if not household:
        return queryset
    if not household.isdigit():
        raise ValidationError({"household": "Must be a number."})
    return queryset.filter(household_id=household)


class VisitList(generics.ListCreateAPIView):
    serializer_class = VisitSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        return by_household(Visit.objects.all(), self.request)

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


class VisitDetail(generics.RetrieveUpdateAPIView):
    queryset = Visit.objects.all()
    serializer_class = VisitOutcomeSerializer
    permission_classes = [IsBHW]


class FollowUpList(generics.ListCreateAPIView):
    serializer_class = FollowUpSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        return by_household(FollowUp.objects.all(), self.request)

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


class FollowUpMove(APIView):
    permission_classes = [IsBHW]

    def post(self, request, pk):
        follow_up = get_object_or_404(FollowUp, pk=pk)
        serializer = MoveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        visit = data.get("visit")
        if visit and visit.household_id != follow_up.household_id:
            raise ValidationError({"visit": "That visit is for another household."})
        try:
            follow_up.move_to(data["status"], data.get("scheduled_date"),
                              data.get("close_reason", ""))
        except RuleError as error:
            raise ValidationError({"status": error.messages})
        if visit:
            follow_up.visit = visit
        follow_up.save()
        return Response(FollowUpSerializer(follow_up).data)