from rest_framework import serializers

from .models import HealthMeasurement

READINGS = ["systolic", "diastolic", "height_cm", "weight_kg", "muac_cm"]


class MeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = HealthMeasurement
        fields = ["id", "date_recorded", *READINGS, "bmi"]

    def validate(self, data):
        if all(data.get(name) is None for name in READINGS):
            raise serializers.ValidationError("Enter at least one measurement.")
        systolic, diastolic = data.get("systolic"), data.get("diastolic")
        if (systolic is None) != (diastolic is None):
            raise serializers.ValidationError("Enter both blood pressure numbers.")
        if systolic is not None and systolic <= diastolic:
            raise serializers.ValidationError("Systolic must be higher than diastolic.")
        return data