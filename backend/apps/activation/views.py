from uuid import uuid4

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsBHW
from apps.residents.models import Resident

from . import storage
from .models import ActivationCode, ActivationRequest, ResidentAccess
from .serializers import ActivationSubmitSerializer, image_type


def age_today(birthdate):
    today = timezone.localdate()
    had_birthday = (today.month, today.day) >= (birthdate.month, birthdate.day)
    return today.year - birthdate.year - (0 if had_birthday else 1)


class IssueActivationCode(APIView):
    permission_classes = [IsBHW]

    def post(self, request, pk):
        resident = get_object_or_404(Resident, pk=pk)
        if age_today(resident.birthdate) < 18:
            raise ValidationError(
                {"detail": "Activation for minors is not yet available."})
        code, record = ActivationCode.issue(resident, request.user)
        return Response(
            {"id": record.id, "code": code, "expires_at": record.expires_at},
            status=201)


class ActivationThrottle(AnonRateThrottle):
    scope = "activation"
    rate = "10/hour"  # per visitor address, to slow down code guessing


def usable(code):
    if code is None or not code.is_usable():
        return False
    resident = code.resident
    return (age_today(resident.birthdate) >= 18
            and not ActivationRequest.objects.filter(
                resident=resident, status="pending").exists()
            and not ResidentAccess.objects.filter(
                resident=resident, relationship="self", revoked_at=None).exists())


@method_decorator(csrf_protect, name="dispatch")
class SubmitActivation(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ActivationThrottle]

    def post(self, request):
        serializer = ActivationSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        saved = []
        try:
            with transaction.atomic():
                # Lock the code so two submissions cannot both use it.
                code = (ActivationCode.objects.select_for_update()
                        .filter(code_hash=ActivationCode.hash_code(data["code"]))
                        .first())
                if not usable(code):
                    raise ValidationError(
                        {"code": "This code is invalid or has expired."})
                if User.objects.filter(email__iexact=data["email"]).exists():
                    raise ValidationError({"email": "This email cannot be used."})

                names = {}
                for field in ("id_file", "certificate_file"):
                    extension, content_type = image_type(data[field])
                    key = f"activation/{uuid4().hex}.{extension}"
                    storage.save(key, data[field].read(), content_type)
                    saved.append(key)
                    names[field] = key

                now = timezone.now()
                ActivationRequest.objects.create(
                    resident=code.resident, code=code, email=data["email"],
                    password_hash=make_password(data["password"]),
                    consent_given_at=now, **names)
                code.used_at = now
                code.save(update_fields=["used_at"])
        except Exception:
            # Do not leave files behind if the request was not saved.
            for key in saved:
                storage.delete(key)
            raise
        return Response({"detail": "Request sent. A BHW will review it."}, status=201)