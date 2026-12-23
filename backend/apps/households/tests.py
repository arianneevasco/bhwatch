from rest_framework.test import APITestCase

from apps.accounts.models import User

URL = "/api/households/"


class HouseholdApiTests(APITestCase):
    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)

    def create(self, code="HH-0001", purok=3):
        return self.client.post(URL, {"code": code, "purok": purok})

    def test_visitor_is_refused(self):
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_resident_cannot_create(self):
        self.log_in_as("resident")
        self.assertEqual(self.create().status_code, 403)

    def test_bhw_can_create(self):
        self.log_in_as("bhw")
        self.assertEqual(self.create().status_code, 201)

    def test_purok_8_is_rejected(self):
        self.log_in_as("bhw")
        self.assertEqual(self.create(purok=8).status_code, 400)

    def test_duplicate_code_is_rejected(self):
        self.log_in_as("bhw")
        self.create()
        self.assertEqual(self.create().status_code, 400)