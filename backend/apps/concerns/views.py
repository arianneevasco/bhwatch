from django.core.exceptions import ValidationError as RuleError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsBHW, IsResident
from apps.activation.models import ResidentAccess
from apps.visits.models import FollowUp

from .serializers import MoveSerializer


def own_access(user):
    return ResidentAccess.objects.filter(
        user=user, relationship="self", revoked_at=None)


class MyRequestList(generics.ListCreateAPIView):
    """A resident's own requests."""
    permission_classes = [IsResident]
    model = None

    def get_queryset(self):
        mine = own_access(self.request.user).values("resident")
        return self.model.objects.filter(resident__in=mine)

    def perform_create(self, serializer):
        access = own_access(self.request.user).select_related("resident").first()
        if not access:
            raise PermissionDenied("No record is linked to this account.")
        serializer.validated_data.pop("notice_accepted")
        # Who and which household come from the login, not from the form.
        serializer.save(
            resident=access.resident, household=access.resident.household,
            submitted_by=self.request.user, notice_accepted_at=timezone.now())


class RequestList(generics.ListAPIView):
    """Every request, for BHWs."""
    permission_classes = [IsBHW]
    model = None

    def get_queryset(self):
        return self.model.objects.select_related("resident", "household", "follow_up")


class RequestMove(APIView):
    permission_classes = [IsBHW]
    model = None

    def post(self, request, pk):
        data = MoveSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        with transaction.atomic():
            item = get_object_or_404(self.model.objects.select_for_update(), pk=pk)
            try:
                item.move_to(data.validated_data["status"],
                             data.validated_data.get("decline_reason", ""))
            except RuleError as error:
                raise ValidationError({"status": error.messages})
            if item.status == "accepted":
                kind = item._meta.verbose_name.capitalize()
                item.follow_up = FollowUp.objects.create(
                    household=item.household, reason=f"{kind} #{item.pk}",
                    recorded_by=request.user)
            item.save()
        return Response({"id": item.pk, "status": item.status})
