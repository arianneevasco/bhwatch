from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.activation.models import ResidentAccess
from apps.households.models import Household
from apps.residents.models import Resident

from .models import Alert, AlertRule

# Made-up numbers that only test the program. They are not clinical thresholds.
RULE = {"metric": "systolic", "comparison": "at_least", "limit": 100,
        "level": "Sample", "min_age": 18, "approver_name": "Sample",
        "approver_position": "Sample", "approved_on": "2026-01-01",
        "approval_reference": "Sample", "active": True}


class AlertApiTests(APITestCase):
    def setUp(self):
        home = Household.objects.create(code="HH-TEST", purok=1)
        self.resident = Resident.objects.create(
            household=home, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        self.url = f"/api/residents/{self.resident.id}/measurements/"
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.client.force_authenticate(self.bhw)

    def add_rule(self, **changes):
        return self.client.post("/api/alert-rules/", {**RULE, **changes})

    def add_reading(self):
        return self.client.post(self.url, {"systolic": 150, "diastolic": 50})

    def resident_login(self):
        user = User.objects.create_user("r@example.com", role="resident")
        ResidentAccess.objects.create(
            user=user, resident=self.resident, relationship="self",
            consent_given_at=timezone.now(), approved_by=self.bhw)
        self.client.force_authenticate(user)

    def test_resident_cannot_see_rules_or_alerts(self):
        self.resident_login()
        for url in ["/api/alert-rules/", "/api/alerts/"]:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_unapproved_rule_cannot_be_switched_on(self):
        self.assertEqual(self.add_rule(approver_name="").status_code, 400)
        pk = self.add_rule(approver_name="", active=False).json()["id"]
        response = self.client.patch(f"/api/alert-rules/{pk}/", {"active": True})
        self.assertEqual(response.status_code, 400)

    def test_saved_limit_cannot_be_changed(self):
        pk = self.add_rule().json()["id"]
        self.client.patch(f"/api/alert-rules/{pk}/", {"limit": 5, "active": False})
        rule = AlertRule.objects.get()
        self.assertEqual((rule.limit, rule.active), (100, False))

    @override_settings(ALLOW_TEST_RULES=False)
    def test_test_rule_is_refused_when_not_allowed(self):
        self.assertEqual(self.add_rule(is_test=True).status_code, 400)

    def test_new_reading_raises_an_alert(self):
        self.add_rule()
        self.assertEqual(self.add_reading().json()["alerts"], ["Sample"])
        self.assertEqual(len(self.client.get("/api/alerts/").json()), 1)

    def test_says_when_no_rule_applies(self):
        self.add_rule()
        note = self.add_reading().json()["no_rule_for"]
        self.assertEqual(note, ["Diastolic blood pressure"])

    def test_resident_records_do_not_include_alerts(self):
        self.add_rule()
        self.add_reading()
        self.resident_login()
        reading = self.client.get("/api/me/records/").json()[0]["measurements"][0]
        self.assertNotIn("alerts", reading)

    def test_alert_is_reviewed_once(self):
        self.add_rule()
        self.add_reading()
        url = f"/api/alerts/{Alert.objects.get().id}/review/"
        self.assertEqual(self.client.post(url).json()["status"], "reviewed")
        self.assertEqual(self.client.post(url).status_code, 400)