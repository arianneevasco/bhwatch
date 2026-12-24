from rest_framework import serializers

from .models import FollowUp, Visit


class VisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visit
        fields = ["id", "household", "date", "purpose", "outcome"]


class VisitOutcomeSerializer(VisitSerializer):
    class Meta(VisitSerializer.Meta):
        read_only_fields = ["household", "date", "purpose"]


class FollowUpSerializer(serializers.ModelSerializer):
    class Meta:
        model = FollowUp
        fields = ["id", "household", "reason", "status",
                  "scheduled_date", "visit", "close_reason"]
        read_only_fields = ["status", "scheduled_date", "visit", "close_reason"]


class MoveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=FollowUp.Status.choices)
    scheduled_date = serializers.DateField(required=False)
    close_reason = serializers.CharField(required=False, max_length=200)
    visit = serializers.PrimaryKeyRelatedField(
        queryset=Visit.objects.all(), required=False)