from rest_framework import serializers

from apps.households.models import Household

from .models import HealthCondition, LifestyleRecord, Resident


class ResidentSerializer(serializers.ModelSerializer):
    household = serializers.PrimaryKeyRelatedField(queryset=Household.objects.all())

    class Meta:
        model = Resident
        fields = ["id", "household", "first_name", "last_name",
                  "birthdate", "sex", "relationship"]
        validators = []  # the one-head rule is checked in validate()

    def validate(self, data):
        current = self.instance
        household = data.get("household", getattr(current, "household", None))
        relationship = data.get("relationship", getattr(current, "relationship", None))
        if relationship == Resident.Relationship.HEAD:
            heads = Resident.objects.filter(household=household, relationship=relationship)
            if current:
                heads = heads.exclude(pk=current.pk)
            if heads.exists():
                raise serializers.ValidationError(
                    {"relationship": "This household already has a head."})
        return data


class HealthConditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = HealthCondition
        fields = ["id", "name", "date_noted"]


class LifestyleSerializer(serializers.ModelSerializer):
    class Meta:
        model = LifestyleRecord
        fields = ["id", "smoking", "alcohol", "activity", "recorded_at"]