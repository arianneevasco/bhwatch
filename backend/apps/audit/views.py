from rest_framework import generics

from apps.accounts.permissions import IsBHW

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogList(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        return AuditLog.objects.select_related("user")[:100]  # newest 100