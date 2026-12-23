from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household

from .models import HealthCondition, Resident


class ResidentRecordTests(APITestCase):
    def setUp(self):
        household = Household.objects.create(code="HH-TEST", purok=1)
        self.resident = Resident.objects.create(
            household=household, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        self.url = f"/api/residents/{self.resident.id}/"
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.client.force_authenticate(self.bhw)

    def add_condition(self, **data):
        return self.client.post(self.url + "conditions/", {"name": "Sample condition", **data})

    def test_resident_account_is_refused(self):
        other = User.objects.create_user("r@example.com", role="resident")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url + "conditions/").status_code, 403)

    def test_recorder_is_saved_automatically(self):
        self.assertEqual(self.add_condition().status_code, 201)
        self.assertEqual(HealthCondition.objects.get().recorded_by, self.bhw)

    def test_future_date_is_rejected(self):
        self.assertEqual(self.add_condition(date_noted="2999-01-01").status_code, 400)

    def test_unknown_resident_is_not_found(self):
        response = self.client.get("/api/residents/999/conditions/")
        self.assertEqual(response.status_code, 404)

    def test_habits_default_to_not_asked(self):
        response = self.client.post(self.url + "lifestyle/", {})
        self.assertEqual(response.json()["smoking"], "not_asked")

    def test_lifestyle_history_is_kept(self):
        self.client.post(self.url + "lifestyle/", {"smoking": "current"})
        self.client.post(self.url + "lifestyle/", {"smoking": "former"})
        self.assertEqual(len(self.client.get(self.url + "lifestyle/").json()), 2)