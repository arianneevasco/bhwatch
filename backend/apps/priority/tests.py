from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.alerts.models import Alert, AlertRule
from apps.concerns.models import Concern
from apps.households.models import Household
from apps.measurements.models import HealthMeasurement
from apps.residents.models import Resident
from apps.visits.models import FollowUp, Visit

from .engine import rank_households
from .models import PriorityRule

# Made-up points and limits. They are not approved values.
APPROVAL = {"approver_name": "Sample", "approver_position": "Sample",
            "approved_on": "2026-01-01", "approval_reference": "Sample"}


@override_settings(ALLOW_TEST_RULES=False)
class PriorityTests(TestCase):
    def setUp(self):
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.home = Household.objects.create(code="HH-A", purok=1)
        self.anne = self.person("Anne", "head")

    def person(self, name, relationship):
        return Resident.objects.create(
            household=self.home, first_name=name, last_name="Test",
            birthdate="1990-01-01", sex="female", relationship=relationship)

    def rule(self, criterion, points=1, **extra):
        return PriorityRule.objects.create(
            criterion=criterion, points=points, active=True,
            created_by=self.bhw, **APPROVAL, **extra)

    def concern(self, resident, **extra):
        return Concern.objects.create(
            resident=resident, household=self.home, submitted_by=self.bhw,
            description="Sample", notice_accepted_at=timezone.now(), **extra)

    def reading(self, systolic, day, alert_rule=None):
        item = HealthMeasurement.objects.create(
            resident=self.anne, systolic=systolic, diastolic=50,
            date_recorded=day, recorded_by=self.bhw)
        if alert_rule:
            Alert.objects.create(resident=self.anne, measurement=item,
                                 rule=alert_rule, value=systolic)

    def alert_rule(self, comparison="at_least"):
        return AlertRule.objects.create(
            metric="systolic", comparison=comparison, limit=100, level="Sample",
            min_age=18, active=True, created_by=self.bhw, **APPROVAL)

    def top(self):
        return rank_households()[0]

    def test_no_rule_means_no_points(self):
        self.concern(self.anne)
        self.assertEqual(self.top()["score"], 0)

    def test_counts_once_and_names_everyone(self):
        self.rule("concern", 4)
        self.concern(self.anne)
        self.concern(self.anne)
        self.concern(self.person("Ben", "child"))
        self.assertEqual(self.top()["score"], 4)
        self.assertEqual(self.top()["breakdown"][0]["residents"],
                         ["Anne Test", "Ben Test"])

    def test_completed_concern_does_not_count(self):
        self.rule("concern", 4)
        self.concern(self.anne, status="completed")
        self.assertEqual(self.top()["score"], 0)

    def test_only_the_latest_blood_pressure_counts(self):
        self.rule("high_bp", 5)
        rule = self.alert_rule()
        self.reading(150, "2026-01-01", rule)
        self.assertEqual(self.top()["score"], 5)
        self.reading(90, "2026-02-01")
        self.assertEqual(self.top()["score"], 0)

    def test_low_blood_pressure_alert_is_not_high(self):
        self.rule("high_bp", 5)
        self.reading(80, "2026-01-01", self.alert_rule("below"))
        self.assertEqual(self.top()["score"], 0)

    def test_low_blood_pressure_has_its_own_points(self):
        self.rule("high_bp", 5)
        self.rule("low_bp", 3)
        self.reading(80, "2026-01-01", self.alert_rule("below"))
        self.assertEqual(self.top()["score"], 3)

    def test_follow_up_of_an_open_concern_is_not_counted_twice(self):
        self.rule("concern", 4)
        self.rule("follow_up", 3)
        follow_up = FollowUp.objects.create(
            household=self.home, reason="Concern", recorded_by=self.bhw)
        concern = self.concern(self.anne, status="accepted", follow_up=follow_up)
        self.assertEqual(self.top()["score"], 4)
        concern.status = "completed"
        concern.save()
        self.assertEqual(self.top()["score"], 3)

    def test_no_recent_visit_uses_the_number_of_days(self):
        self.rule("no_recent_visit", 2, days=30)
        self.assertEqual(self.top()["score"], 2)
        Visit.objects.create(household=self.home, purpose="Check",
                             recorded_by=self.bhw,
                             date=timezone.localdate() - timedelta(days=30))
        self.assertEqual(self.top()["score"], 0)

    def test_tie_goes_to_the_longest_wait(self):
        Household.objects.create(code="HH-B", purok=1)
        Visit.objects.create(household=self.home, purpose="Check", recorded_by=self.bhw)
        self.assertEqual([h["code"] for h in rank_households()], ["HH-B", "HH-A"])

    def test_unapproved_rule_cannot_be_switched_on(self):
        rule = PriorityRule(criterion="concern", points=1, active=True,
                            created_by=self.bhw)
        with self.assertRaises(ValidationError):
            rule.full_clean()