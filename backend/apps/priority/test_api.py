from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household

URL = "/api/priority-rules/"
# Made-up points. They are not approved values.
RULE = {"criterion": "no_recent_visit", "points": 2, "days": 30, "active": True,
        "approver_name": "Sample", "approver_position": "Sample",
        "approved_on": "2026-01-01", "approval_reference": "Sample"}


class PriorityApiTests(APITestCase):
    def setUp(self):
        Household.objects.create(code="HH-TEST", purok=1)
        self.log_in_as("bhw")

    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)

    def add(self, **changes):
        return self.client.post(URL, {**RULE, **changes})

    def switch(self, pk, active):
        return self.client.patch(f"{URL}{pk}/", {"active": active})

    def test_resident_account_is_refused(self):
        self.log_in_as("resident")
        for url in [URL, "/api/priority/"]:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_unapproved_rule_cannot_be_switched_on(self):
        self.assertEqual(self.add(approver_name="").status_code, 400)

    def test_only_one_rule_per_criterion_can_be_on(self):
        first = self.add().json()["id"]
        self.assertEqual(self.add().status_code, 400)
        second = self.add(active=False).json()["id"]
        self.assertEqual(self.switch(second, True).status_code, 400)
        self.switch(first, False)
        self.assertEqual(self.switch(second, True).status_code, 200)

    @override_settings(ALLOW_TEST_RULES=False)
    def test_test_rule_is_refused_when_not_allowed(self):
        self.assertEqual(self.add(is_test=True).status_code, 400)

    def test_zero_points_are_refused(self):
        self.assertEqual(self.add(points=0).status_code, 400)

    def test_says_when_no_rule_is_configured(self):
        self.assertFalse(self.client.get("/api/priority/").json()["configured"])

    def test_ranking_shows_the_breakdown(self):
        self.add()
        household = self.client.get("/api/priority/").json()["households"][0]
        self.assertEqual(household["score"], 2)
        self.assertEqual(household["breakdown"][0]["criterion"], "No recent visit")