from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "user", "action", "path", "object_id", "status", "created_at"]