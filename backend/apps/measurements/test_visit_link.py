from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household
from apps.residents.models import Resident
from apps.visits.models import Visit


class VisitLinkTests(APITestCase):
    def setUp(self):
        self.home = Household.objects.create(code="HH-TEST", purok=1)
        resident = Resident.objects.create(
            household=self.home, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        self.url = f"/api/residents/{resident.id}/measurements/"
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.client.force_authenticate(self.bhw)

    def add_with_visit(self, household):
        visit = Visit.objects.create(
            household=household, date="2026-01-10", purpose="Check",
            recorded_by=self.bhw)
        return self.client.post(self.url, {"weight_kg": 70, "visit": visit.id})

    def test_reading_takes_the_visit_date(self):
        response = self.add_with_visit(self.home)
        self.assertEqual(response.json()["date_recorded"], "2026-01-10")

    def test_visit_from_another_household_is_refused(self):
        other = Household.objects.create(code="HH-OTHER", purok=2)
        self.assertEqual(self.add_with_visit(other).status_code, 400)
