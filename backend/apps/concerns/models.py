from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.households.models import Household
from apps.residents.models import Resident
from apps.visits.models import FollowUp


class ResidentRequest(models.Model):
    """Shared by concerns and home-visit requests. It has no table itself."""

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        COMPLETED = "completed", "Completed"

    # Each status and the ones that may follow it.
    NEXT = {
        "submitted": ["under_review"],
        "under_review": ["accepted", "declined"],
        "accepted": ["completed"],
        "declined": [],
        "completed": [],
    }

    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="%(class)ss")
    household = models.ForeignKey(
        Household, on_delete=models.PROTECT, related_name="%(class)ss")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.SUBMITTED)
    decline_reason = models.CharField(max_length=300, blank=True)
    follow_up = models.ForeignKey(
        FollowUp, on_delete=models.PROTECT, null=True, blank=True,
        related_name="%(class)ss")
    notice_accepted_at = models.DateTimeField()  # the emergency notice
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-submitted_at"]

    def move_to(self, new_status, decline_reason=""):
        """Change the status in memory. The caller must call save()."""
        if new_status not in self.NEXT[self.status]:
            raise ValidationError("That status change is not allowed.")
        if new_status == self.Status.DECLINED:
            if not decline_reason.strip():
                raise ValidationError("Give a reason for declining.")
            self.decline_reason = decline_reason.strip()
        self.status = new_status


class Concern(ResidentRequest):
    description = models.CharField(max_length=1000)


class HomeVisitRequest(ResidentRequest):
    reason = models.CharField(max_length=1000)
    preferred_date = models.DateField(null=True, blank=True)