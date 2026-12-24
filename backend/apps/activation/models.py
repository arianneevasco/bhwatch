import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from apps.residents.models import Resident

# No 0/O or 1/I/L, so codes are easy to read aloud and type.
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class ActivationCode(models.Model):
    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="activation_codes")
    code_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def hash_code(code):
        return salted_hmac("activation-code", code.strip().upper(),
                           algorithm="sha256").hexdigest()

    @classmethod
    def issue(cls, resident, user):
        """Return (plain_code, record). The plain code is never stored."""
        now = timezone.now()
        code = "".join(secrets.choice(ALPHABET) for _ in range(8))
        with transaction.atomic():
            # A new code ends any older unused one.
            cls.objects.filter(
                resident=resident, used_at=None, expires_at__gt=now
            ).update(expires_at=now)
            record = cls.objects.create(
                resident=resident, code_hash=cls.hash_code(code), created_by=user,
                expires_at=now + timedelta(days=settings.ACTIVATION_CODE_DAYS))
        return code, record

    def is_usable(self):
        return self.used_at is None and timezone.now() < self.expires_at