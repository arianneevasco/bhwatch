from django.conf import settings
from django.core.exceptions import ValidationError as DjangoError
from django.utils import timezone
from rest_framework import serializers

from .models import PriorityRule


def check_rule(rule):
    try:
        rule.clean()
    except DjangoError as error:
        raise serializers.ValidationError(error.messages)
    others = PriorityRule.objects.filter(
        criterion=rule.criterion, active=True).exclude(pk=rule.pk)
    if rule.active and others.exists():
        raise serializers.ValidationError(
            "Another rule for this criterion is on. Switch it off first.")


class PriorityRuleSerializer(serializers.ModelSerializer):
    criterion = serializers.ChoiceField(choices=PriorityRule.Criterion.choices)
    points = serializers.IntegerField(min_value=1, max_value=100)

    class Meta:
        model = PriorityRule
        fields = ["id", "criterion", "points", "days", "approver_name",
                  "approver_position", "approved_on", "approval_reference",
                  "is_test", "active"]
        validators = []  # check_rule() handles the one-active-rule limit

    def validate_approved_on(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("The approval date is in the future.")
        return value

    def validate(self, data):
        if data.get("is_test") and not settings.ALLOW_TEST_RULES:
            raise serializers.ValidationError("Test rules are not allowed here.")
        check_rule(PriorityRule(**data))
        return data


class PrioritySwitchSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriorityRule
        fields = ["id", "active"]
        validators = []

    def validate(self, data):
        if data.get("active"):
            self.instance.active = True
            check_rule(self.instance)
        return data