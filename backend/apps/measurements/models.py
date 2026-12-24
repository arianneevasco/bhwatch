from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.residents.models import Resident, not_in_future


def between(low, high):
    return [MinValueValidator(low), MaxValueValidator(high)]


class HealthMeasurement(models.Model):
    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="measurements")
    visit = models.ForeignKey(
        "visits.Visit", on_delete=models.PROTECT, null=True, blank=True,
        related_name="measurements")
    date_recorded = models.DateField(
        default=timezone.localdate, validators=[not_in_future])
    # Limits only catch typing mistakes. They are not clinical thresholds.
    systolic = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=between(40, 300))
    diastolic = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=between(20, 200))
    height_cm = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True,
        validators=between(30, 250))
    weight_kg = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=between(1, 300))
    muac_cm = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=between(5, 60))
    bmi = models.DecimalField(
        max_digits=5, decimal_places=1, null=True, editable=False)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_recorded", "created_at"]

    def save(self, *args, **kwargs):
        self.bmi = None
        if self.height_cm and self.weight_kg:
            metres = Decimal(str(self.height_cm)) / 100
            value = Decimal(str(self.weight_kg)) / metres ** 2
            self.bmi = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        super().save(*args, **kwargs)