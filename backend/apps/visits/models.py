from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.households.models import Household
from apps.residents.models import not_in_future


class Visit(models.Model):
    household = models.ForeignKey(
        Household, on_delete=models.PROTECT, related_name="visits")
    date = models.DateField(default=timezone.localdate, validators=[not_in_future])
    purpose = models.CharField(max_length=200)
    outcome = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]


class FollowUp(models.Model):
    class Status(models.TextChoices):
        # Keep this order: each status may only move to the one after it.
        PENDING = "pending", "Pending"
        SCHEDULED = "scheduled", "Scheduled"
        VISITED = "visited", "Visited"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    household = models.ForeignKey(
        Household, on_delete=models.PROTECT, related_name="follow_ups")
    reason = models.CharField(max_length=200)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING)
    scheduled_date = models.DateField(null=True, blank=True)
    visit = models.ForeignKey(
        Visit, on_delete=models.PROTECT, null=True, blank=True,
        related_name="follow_ups")
    close_reason = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def move_to(self, new_status, scheduled_date=None, close_reason=""):
        """Change the status in memory. The caller must call save()."""
        order = list(self.Status.values)
        if self.status == self.Status.CLOSED:
            raise ValidationError("A closed follow-up cannot be changed.")
        if new_status != order[order.index(self.status) + 1]:
            if new_status != self.Status.CLOSED:
                raise ValidationError("Move one step forward, or close it.")
            if not close_reason.strip():
                raise ValidationError("Give a reason for closing early.")
        if new_status == self.Status.SCHEDULED:
            date = scheduled_date or self.scheduled_date
            if not date:
                raise ValidationError("Choose a scheduled date.")
            self.scheduled_date = date
        if new_status == self.Status.CLOSED:
            self.close_reason = close_reason.strip()
        self.status = new_status