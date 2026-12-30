import logging

from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsBHW
from apps.audit.models import AuditLog

from . import storage
from .models import ActivationRequest, ResidentAccess

FILES = {"id": "id_file", "certificate": "certificate_file"}


class PendingSerializer(serializers.ModelSerializer):
    resident_name = serializers.StringRelatedField(source="resident")
    household = serializers.CharField(source="resident.household.code")
    birthdate = serializers.DateField(source="resident.birthdate")

    class Meta:
        model = ActivationRequest
        fields = ["id", "resident_name", "household", "birthdate",
                  "email", "submitted_at"]


class PendingList(generics.ListAPIView):
    serializer_class = PendingSerializer
    permission_classes = [IsBHW]

    def get_queryset(self):
        return (ActivationRequest.objects.filter(status="pending")
                .select_related("resident__household"))


class DocumentView(APIView):
    permission_classes = [IsBHW]

    def get(self, request, pk, kind):
        item = get_object_or_404(ActivationRequest, pk=pk, status="pending")
        name = getattr(item, FILES.get(kind, ""), "")
        if not name:
            raise Http404
        content = storage.read(name)
        # Looking at an identity document is recorded too.
        AuditLog.objects.create(
            user=request.user, action="VIEW", path=request.path, object_id=item.pk)
        response = HttpResponse(
            content,
            content_type="image/png" if name.endswith(".png") else "image/jpeg")
        response["Cache-Control"] = "no-store"
        return response


def delete_documents(item):
    """Delete the stored files. A name is kept if its deletion fails."""
    for field in FILES.values():
        name = getattr(item, field)
        if not name:
            continue
        try:
            storage.delete(name)
        except Exception:
            logging.getLogger(__name__).exception("Could not delete a document")
        else:
            setattr(item, field, "")
    item.save(update_fields=list(FILES.values()))


class Review(APIView):
    permission_classes = [IsBHW]
    decision = None

    def post(self, request, pk):
        with transaction.atomic():
            item = get_object_or_404(
                ActivationRequest.objects.select_for_update(), pk=pk)
            if item.status != "pending":
                raise ValidationError({"detail": "This request was already reviewed."})
            if self.decision == "approved":
                self.create_account(request, item)
            item.status = self.decision
            item.password_hash = ""
            item.reviewed_by = request.user
            item.reviewed_at = timezone.now()
            item.save()
            # Delete the files only after the decision is safely saved.
            transaction.on_commit(lambda: delete_documents(item))
        return Response({"id": item.pk, "status": item.status})

    def create_account(self, request, item):
        if User.objects.filter(email__iexact=item.email).exists():
            raise ValidationError({"detail": "That email already has an account."})
        if ResidentAccess.objects.filter(
                resident=item.resident, relationship="self", revoked_at=None).exists():
            raise ValidationError({"detail": "This resident already has an account."})
        user = User.objects.create(
            email=item.email, password=item.password_hash, role=User.Role.RESIDENT,
            first_name=item.resident.first_name, last_name=item.resident.last_name)
        ResidentAccess.objects.create(
            user=user, resident=item.resident, relationship="self",
            consent_given_at=item.consent_given_at, approved_by=request.user)