from django.conf import settings
from django.core.exceptions import ValidationError as DjangoError
from django.utils import timezone
from rest_framework import serializers

from apps.measurements.serializers import MeasurementSerializer

from .engine import metrics_without_rule
from .models import Alert, AlertRule


def check_rule(rule):
    try:
        rule.clean()
    except DjangoError as error:
        raise serializers.ValidationError(error.messages)


class AlertRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertRule
        fields = ["id", "metric", "comparison", "limit", "level", "min_age",
                  "max_age", "approver_name", "approver_position",
                  "approved_on", "approval_reference", "is_test", "active"]

    def validate_approved_on(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("The approval date is in the future.")
        return value

    def validate(self, data):
        if data.get("is_test") and not settings.ALLOW_TEST_RULES:
            raise serializers.ValidationError("Test rules are not allowed here.")
        check_rule(AlertRule(**data))
        return data


class RuleSwitchSerializer(serializers.ModelSerializer):
    """A saved rule can only be switched on or off."""

    class Meta:
        model = AlertRule
        fields = ["id", "active"]

    def validate(self, data):
        if data.get("active"):
            self.instance.active = True
            check_rule(self.instance)
        return data


class AlertSerializer(serializers.ModelSerializer):
    resident_name = serializers.StringRelatedField(source="resident")
    household_code = serializers.CharField(source="resident.household.code")
    date_recorded = serializers.DateField(source="measurement.date_recorded")
    metric = serializers.CharField(source="rule.get_metric_display")
    comparison = serializers.CharField(source="rule.get_comparison_display")
    limit = serializers.DecimalField(
        source="rule.limit", max_digits=5, decimal_places=1)
    level = serializers.CharField(source="rule.level")
    is_test = serializers.BooleanField(source="rule.is_test")

    class Meta:
        model = Alert
        fields = ["id", "resident_name", "household_code", "date_recorded",
                  "metric", "value", "comparison", "limit", "level",
                  "is_test", "status"]


class BhwMeasurementSerializer(MeasurementSerializer):
    """Adds alert details. Residents keep using the plain serializer."""
    alerts = serializers.SerializerMethodField()
    no_rule_for = serializers.SerializerMethodField()

    class Meta(MeasurementSerializer.Meta):
        fields = [*MeasurementSerializer.Meta.fields, "alerts", "no_rule_for"]

    def get_alerts(self, measurement):
        return [alert.rule.level for alert in measurement.alerts.select_related("rule")]

    def get_no_rule_for(self, measurement):
        # Only reported at the moment a reading is saved.
        if self.context["request"].method != "POST":
            return []
        return metrics_without_rule(measurement)