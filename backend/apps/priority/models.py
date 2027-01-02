from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.alerts.models import APPROVAL_FIELDS


class PriorityRule(models.Model):
    class Criterion(models.TextChoices):
        HIGH_BP = "high_bp", "High blood pressure"
        LOW_BP = "low_bp", "Low blood pressure"
        ABNORMAL_BMI = "abnormal_bmi", "Abnormal BMI"
        CONCERN = "concern", "Unresolved concern"
        VISIT_REQUEST = "visit_request", "Pending visit request"
        FOLLOW_UP = "follow_up", "Pending follow-up"
        NO_RECENT_VISIT = "no_recent_visit", "No recent visit"
        CONDITION = "condition", "Recorded health condition"

    criterion = models.CharField(max_length=20, choices=Criterion.choices)
    points = models.PositiveSmallIntegerField()
    days = models.PositiveSmallIntegerField(null=True, blank=True)
    approver_name = models.CharField(max_length=100, blank=True)
    approver_position = models.CharField(max_length=100, blank=True)
    approved_on = models.DateField(null=True, blank=True)
    approval_reference = models.CharField(max_length=200, blank=True)
    is_test = models.BooleanField(default=False)
    active = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criterion", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["criterion"], condition=models.Q(active=True),
                name="one_active_priority_rule_per_criterion"),
            models.CheckConstraint(
                condition=(
                    models.Q(active=False) | models.Q(is_test=True)
                    | (models.Q(approved_on__isnull=False)
                       & ~models.Q(approver_name="")
                       & ~models.Q(approver_position="")
                       & ~models.Q(approval_reference=""))),
                name="active_priority_rule_needs_approval"),
        ]

    def clean(self):
        if self.criterion == self.Criterion.NO_RECENT_VISIT and not self.days:
            raise ValidationError("Enter the number of days without a visit.")
        approved = all(getattr(self, name) for name in APPROVAL_FIELDS)
        if self.active and not self.is_test and not approved:
            raise ValidationError(
                "Fill in all approval details before switching a rule on.")