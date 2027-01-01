from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.measurements.models import HealthMeasurement
from apps.residents.models import Resident

APPROVAL_FIELDS = ["approver_name", "approver_position",
                   "approved_on", "approval_reference"]


class AlertRule(models.Model):
    class Metric(models.TextChoices):
        SYSTOLIC = "systolic", "Systolic blood pressure"
        DIASTOLIC = "diastolic", "Diastolic blood pressure"
        BMI = "bmi", "BMI"
        MUAC = "muac_cm", "MUAC"

    class Comparison(models.TextChoices):
        AT_LEAST = "at_least", "At or above"
        BELOW = "below", "Below"

    metric = models.CharField(max_length=10, choices=Metric.choices)
    comparison = models.CharField(max_length=10, choices=Comparison.choices)
    limit = models.DecimalField(max_digits=5, decimal_places=1)
    level = models.CharField(max_length=50)
    min_age = models.PositiveSmallIntegerField()
    max_age = models.PositiveSmallIntegerField(null=True, blank=True)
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
        ordering = ["metric", "limit"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(active=False) | models.Q(is_test=True)
                    | (models.Q(approved_on__isnull=False)
                       & ~models.Q(approver_name="")
                       & ~models.Q(approver_position="")
                       & ~models.Q(approval_reference=""))),
                name="active_rule_needs_approval")
        ]

    def clean(self):
        if (self.max_age is not None and self.min_age is not None
                and self.max_age < self.min_age):
            raise ValidationError("The oldest age is below the youngest age.")
        approved = all(getattr(self, name) for name in APPROVAL_FIELDS)
        if self.active and not self.is_test and not approved:
            raise ValidationError(
                "Fill in all approval details before switching a rule on.")

    def covers_age(self, age):
        return self.min_age <= age and (self.max_age is None or age <= self.max_age)

    def is_met(self, value):
        if self.comparison == self.Comparison.AT_LEAST:
            return value >= self.limit
        return value < self.limit


class Alert(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        REVIEWED = "reviewed", "Reviewed"

    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="alerts")
    measurement = models.ForeignKey(
        HealthMeasurement, on_delete=models.PROTECT, related_name="alerts")
    rule = models.ForeignKey(
        AlertRule, on_delete=models.PROTECT, related_name="alerts")
    value = models.DecimalField(max_digits=5, decimal_places=1)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        null=True, blank=True, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["measurement", "rule"], name="one_alert_per_reading_and_rule")
        ]