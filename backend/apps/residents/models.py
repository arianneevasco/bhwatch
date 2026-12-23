from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.conf import settings

from apps.households.models import Household


def not_in_future(value):
    if value > timezone.localdate():
        raise ValidationError("Date cannot be in the future.")


class Resident(models.Model):
    class Sex(models.TextChoices):
        FEMALE = "female", "Female"
        MALE = "male", "Male"

    class Relationship(models.TextChoices):
        HEAD = "head", "Head"
        SPOUSE = "spouse", "Spouse"
        CHILD = "child", "Child"
        PARENT = "parent", "Parent"
        OTHER = "other", "Other"

    household = models.ForeignKey(
        Household, on_delete=models.PROTECT, related_name="residents"
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    birthdate = models.DateField(validators=[not_in_future])
    sex = models.CharField(max_length=6, choices=Sex.choices)
    relationship = models.CharField(max_length=6, choices=Relationship.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["last_name", "first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["household"],
                condition=models.Q(relationship="head"),
                name="one_head_per_household",
            )
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class HealthCondition(models.Model):
    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="conditions"
    )
    name = models.CharField(max_length=100)
    date_noted = models.DateField(
        default=timezone.localdate, validators=[not_in_future]
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["-date_noted"]


class LifestyleRecord(models.Model):
    class Habit(models.TextChoices):
        NOT_ASKED = "not_asked", "Not asked"
        NEVER = "never", "Never"
        FORMER = "former", "Former"
        CURRENT = "current", "Current"

    class Activity(models.TextChoices):
        NOT_ASKED = "not_asked", "Not asked"
        ACTIVE = "active", "Active"
        NOT_ACTIVE = "not_active", "Not active"

    resident = models.ForeignKey(
        Resident, on_delete=models.PROTECT, related_name="lifestyle_records"
    )
    smoking = models.CharField(
        max_length=10, choices=Habit.choices, default=Habit.NOT_ASKED
    )
    alcohol = models.CharField(
        max_length=10, choices=Habit.choices, default=Habit.NOT_ASKED
    )
    activity = models.CharField(
        max_length=10, choices=Activity.choices, default=Activity.NOT_ASKED
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]