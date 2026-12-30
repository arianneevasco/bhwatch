from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsResident
from apps.measurements.serializers import MeasurementSerializer
from apps.residents.serializers import (HealthConditionSerializer,
                                        LifestyleSerializer)

from .models import ResidentAccess


def record_for(resident):
    latest = resident.lifestyle_records.first()
    # Only status and date: a follow-up's reason may mention other members.
    follow_ups = resident.household.follow_ups.exclude(status="closed")
    return {
        "name": str(resident),
        "household": resident.household.code,
        "birthdate": resident.birthdate,
        "sex": resident.sex,
        "conditions": HealthConditionSerializer(
            resident.conditions.all(), many=True).data,
        "lifestyle": LifestyleSerializer(latest).data if latest else None,
        "measurements": MeasurementSerializer(
            resident.measurements.all(), many=True).data,
        "follow_ups": list(follow_ups.values("id", "status", "scheduled_date")),
    }


class MyRecords(APIView):
    permission_classes = [IsResident]

    def get(self, request):
        # The records come from the login, never from an ID in the address.
        granted = ResidentAccess.objects.filter(
            user=request.user, relationship="self", revoked_at=None
        ).select_related("resident__household")
        response = Response([record_for(item.resident) for item in granted])
        response["Cache-Control"] = "no-store"
        return response