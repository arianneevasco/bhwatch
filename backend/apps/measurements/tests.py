from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household
from apps.residents.models import Resident


class MeasurementApiTests(APITestCase):
    def setUp(self):
        household = Household.objects.create(code="HH-TEST", purok=1)
        resident = Resident.objects.create(
            household=household, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        self.url = f"/api/residents/{resident.id}/measurements/"
        self.log_in_as("bhw")

    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)

    def add(self, **data):
        return self.client.post(self.url, data)

    def test_resident_account_is_refused(self):
        self.log_in_as("resident")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_bmi_matches_manual_calculation(self):
        # (weight, height, expected) worked out by hand
        for weight, height, expected in [(70, 170, "24.2"), (45, 150, "20.0"), (80, 160, "31.3")]:
            response = self.add(weight_kg=weight, height_cm=height)
            self.assertEqual(response.json()["bmi"], expected)

    def test_no_bmi_without_height(self):
        self.assertIsNone(self.add(weight_kg=70).json()["bmi"])

    def test_typed_bmi_is_ignored(self):
        response = self.add(weight_kg=70, height_cm=170, bmi=99)
        self.assertEqual(response.json()["bmi"], "24.2")

    def test_empty_reading_is_rejected(self):
        self.assertEqual(self.add().status_code, 400)

    def test_half_blood_pressure_is_rejected(self):
        self.assertEqual(self.add(systolic=120).status_code, 400)

    def test_swapped_blood_pressure_is_rejected(self):
        self.assertEqual(self.add(systolic=80, diastolic=120).status_code, 400)

    def test_history_is_not_overwritten(self):
        self.add(weight_kg=70)
        self.add(weight_kg=71)
        self.assertEqual(len(self.client.get(self.url).json()), 2)