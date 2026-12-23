from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household

URL = "/api/residents/"


class ResidentApiTests(APITestCase):
    def setUp(self):
        self.household = Household.objects.create(code="HH-TEST", purok=1)

    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)

    def create(self, **changes):
        data = {"household": self.household.id, "first_name": "Test",
                "last_name": "Person", "birthdate": "1990-01-01",
                "sex": "female", "relationship": "head"}
        return self.client.post(URL, {**data, **changes})

    def test_resident_account_is_refused(self):
        self.log_in_as("resident")
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_second_head_is_rejected(self):
        self.log_in_as("bhw")
        self.assertEqual(self.create().status_code, 201)
        self.assertEqual(self.create().status_code, 400)

    def test_other_members_can_join_after_the_head(self):
        self.log_in_as("bhw")
        self.create()
        self.assertEqual(self.create(relationship="child").status_code, 201)
        self.assertEqual(self.create(relationship="child").status_code, 201)

    def test_head_can_be_edited(self):
        self.log_in_as("bhw")
        pk = self.create().json()["id"]
        response = self.client.patch(f"{URL}{pk}/", {"first_name": "New"})
        self.assertEqual(response.status_code, 200)

    def test_future_birthdate_is_rejected(self):
        self.log_in_as("bhw")
        self.assertEqual(self.create(birthdate="2999-01-01").status_code, 400)

    def test_list_can_be_filtered_by_household(self):
        self.log_in_as("bhw")
        self.create()
        self.assertEqual(len(self.client.get(URL, {"household": self.household.id}).json()), 1)
        self.assertEqual(self.client.get(URL, {"household": 999}).json(), [])