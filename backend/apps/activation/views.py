from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsBHW
from apps.residents.models import Resident

from .models import ActivationCode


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