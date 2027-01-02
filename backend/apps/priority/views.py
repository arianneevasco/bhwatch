from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsBHW

from .engine import active_rules, rank_households
from .models import PriorityRule
from .serializers import PriorityRuleSerializer, PrioritySwitchSerializer


class RuleList(generics.ListCreateAPIView):
    queryset = PriorityRule.objects.all()
    serializer_class = PriorityRuleSerializer
    permission_classes = [IsBHW]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class RuleSwitch(generics.UpdateAPIView):
    queryset = PriorityRule.objects.all()
    serializer_class = PrioritySwitchSerializer
    permission_classes = [IsBHW]
    http_method_names = ["patch", "options"]


class Ranking(APIView):
    permission_classes = [IsBHW]

    def get(self, request):
        response = Response({
            "configured": bool(active_rules()),
            "households": rank_households(),
        })
        response["Cache-Control"] = "no-store"
        return response