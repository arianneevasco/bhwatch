from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.households.models import Household
from apps.measurements.models import HealthMeasurement
from apps.residents.models import Resident

from .engine import evaluate
from .models import AlertRule

# Made-up numbers that only test the program. They are not clinical thresholds.
APPROVAL = {"approver_name": "Sample", "approver_position": "Sample",
            "approved_on": date(2026, 1, 1), "approval_reference": "Sample"}


class AlertTests(TestCase):
    def setUp(self):
        home = Household.objects.create(code="HH-TEST", purok=1)
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.resident = Resident.objects.create(
            household=home, first_name="Test", last_name="Person",
            birthdate=date(1990, 1, 1), sex="female", relationship="head")

    def rule(self, limit=100, **changes):
        fields = {"metric": "systolic", "comparison": "at_least", "limit": limit,
                  "level": "Sample", "min_age": 18, "active": True,
                  "created_by": self.bhw, **APPROVAL}
        return AlertRule.objects.create(**{**fields, **changes})

    def reading(self, systolic):
        return HealthMeasurement.objects.create(
            resident=self.resident, systolic=systolic, diastolic=50,
            date_recorded=date(2026, 6, 1), recorded_by=self.bhw)

    def test_no_rule_means_no_alert(self):
        self.assertEqual(evaluate(self.reading(250)), [])

    def test_limit_itself_raises_an_alert(self):
        self.rule(100)
        self.assertEqual(len(evaluate(self.reading(100))), 1)
        self.assertEqual(evaluate(self.reading(99)), [])

    def test_switched_off_rule_does_nothing(self):
        self.rule(active=False)
        self.assertEqual(evaluate(self.reading(150)), [])

    def test_age_range_is_respected(self):
        self.rule(max_age=17, min_age=0)
        self.assertEqual(evaluate(self.reading(150)), [])

    def test_only_the_strictest_limit_raises_an_alert(self):
        self.rule(100, level="Lower")
        self.rule(140, level="Higher")
        alerts = evaluate(self.reading(150))
        self.assertEqual([a.rule.level for a in alerts], ["Higher"])

    def test_below_rule(self):
        self.rule(90, comparison="below")
        self.assertEqual(len(evaluate(self.reading(80))), 1)

    def test_rule_without_approval_cannot_be_switched_on(self):
        rule = AlertRule(metric="bmi", comparison="at_least", limit=1, level="x",
                         min_age=18, active=True, created_by=self.bhw)
        with self.assertRaises(ValidationError):
            rule.full_clean()

    def test_test_rule_runs_only_when_allowed(self):
        self.rule(is_test=True, approver_name="")
        with override_settings(ALLOW_TEST_RULES=False):
            self.assertEqual(evaluate(self.reading(150)), [])
        with override_settings(ALLOW_TEST_RULES=True):
            self.assertEqual(len(evaluate(self.reading(150))), 1)