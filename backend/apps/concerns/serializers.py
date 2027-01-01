from django.utils import timezone
from rest_framework import serializers

from .models import Concern, HomeVisitRequest

COMMON = ["id", "resident_name", "household_code", "status", "decline_reason",
          "submitted_at", "scheduled_date", "notice_accepted"]


class RequestSerializer(serializers.ModelSerializer):
    resident_name = serializers.StringRelatedField(source="resident")
    household_code = serializers.CharField(source="household.code", read_only=True)
    scheduled_date = serializers.SerializerMethodField()
    notice_accepted = serializers.BooleanField(write_only=True)

    def get_scheduled_date(self, item):
        return item.follow_up.scheduled_date if item.follow_up else None

    def validate_notice_accepted(self, value):
        if not value:
            raise serializers.ValidationError("Read and accept the emergency notice.")
        return value


class ConcernSerializer(RequestSerializer):
    class Meta:
        model = Concern
        fields = [*COMMON, "description"]
        read_only_fields = ["status", "decline_reason"]


class VisitRequestSerializer(RequestSerializer):
    class Meta:
        model = HomeVisitRequest
        fields = [*COMMON, "reason", "preferred_date"]
        read_only_fields = ["status", "decline_reason"]

    def validate_preferred_date(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError("Choose today or a later date.")
        return value


class MoveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Concern.Status.choices)
    decline_reason = serializers.CharField(required=False, max_length=300)