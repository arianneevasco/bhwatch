from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Household(models.Model):
    code = models.CharField(max_length=20, unique=True)
    purok = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(7)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(purok__gte=1, purok__lte=7),
                name="household_purok_1_to_7",
            )
        ]

    def __str__(self):
        return self.code