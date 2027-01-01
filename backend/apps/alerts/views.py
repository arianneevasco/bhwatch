from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsBHW

from .models import Alert, AlertRule
from .serializers import (AlertRuleSerializer, AlertSerializer,
                          RuleSwitchSerializer)


class RuleList(generics.ListCreateAPIView):
    queryset = AlertRule.objects.all()
    serializer_class = AlertRuleSerializer
    permission_classes = [IsBHW]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class RuleSwitch(generics.UpdateAPIView):
    queryset = AlertRule.objects.all()
    serializer_class = RuleSwitchSerializer
    permission_classes = [IsBHW]
    http_method_names = ["patch", "options"]


class AlertList(generics.ListAPIView):
    serializer_class = AlertSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        # "open" sorts before "reviewed", so open alerts come first.
        return (Alert.objects
                .select_related("resident__household", "measurement", "rule")
                .order_by("status", "-created_at")[:100])


class ReviewAlert(APIView):
    permission_classes = [IsBHW]

    def post(self, request, pk):
        alert = get_object_or_404(Alert, pk=pk)
        if alert.status != "open":
            raise ValidationError({"detail": "This alert was already reviewed."})
        alert.status = "reviewed"
        alert.reviewed_by = request.user
        alert.reviewed_at = timezone.now()
        alert.save()
        return Response({"id": alert.pk, "status": alert.status})