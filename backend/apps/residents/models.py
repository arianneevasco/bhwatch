from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.households.models import Household


def not_in_future(value):
    if value > timezone.localdate():
        raise ValidationError("Birthdate cannot be in the future.")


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