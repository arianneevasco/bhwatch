from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household

from .models import Visit


class VisitApiTests(APITestCase):
    def setUp(self):
        self.home = Household.objects.create(code="HH-TEST", purok=1)
        self.bhw = self.log_in_as("bhw")

    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)
        return user

    def add_visit(self):
        return self.client.post("/api/visits/", {"household": self.home.id, "purpose": "Check"})

    def add_follow_up(self, **extra):
        data = {"household": self.home.id, "reason": "Recheck", **extra}
        return self.client.post("/api/follow-ups/", data).json()

    def move(self, follow_up, **data):
        return self.client.post(f"/api/follow-ups/{follow_up['id']}/move/", data)

    def test_resident_account_is_refused(self):
        self.log_in_as("resident")
        self.assertEqual(self.client.get("/api/visits/").status_code, 403)
        self.assertEqual(self.client.get("/api/follow-ups/").status_code, 403)

    def test_visit_records_the_bhw(self):
        self.assertEqual(self.add_visit().status_code, 201)
        self.assertEqual(Visit.objects.get().recorded_by, self.bhw)

    def test_only_outcome_can_be_edited(self):
        pk = self.add_visit().json()["id"]
        response = self.client.patch(f"/api/visits/{pk}/", {"outcome": "Done", "purpose": "Changed"})
        self.assertEqual(response.json()["outcome"], "Done")
        self.assertEqual(response.json()["purpose"], "Check")

    def test_new_follow_up_is_always_pending(self):
        self.assertEqual(self.add_follow_up(status="resolved")["status"], "pending")

    def test_can_schedule(self):
        response = self.move(self.add_follow_up(), status="scheduled", scheduled_date="2027-01-15")
        self.assertEqual(response.json()["scheduled_date"], "2027-01-15")

    def test_skipping_a_step_is_refused(self):
        self.assertEqual(self.move(self.add_follow_up(), status="resolved").status_code, 400)

    def test_early_close_needs_a_reason(self):
        follow_up = self.add_follow_up()
        self.assertEqual(self.move(follow_up, status="closed").status_code, 400)
        response = self.move(follow_up, status="closed", close_reason="Moved away")
        self.assertEqual(response.status_code, 200)

    def test_visit_from_another_household_is_refused(self):
        other = Household.objects.create(code="HH-OTHER", purok=2)
        visit = Visit.objects.create(household=other, purpose="Check", recorded_by=self.bhw)
        response = self.move(self.add_follow_up(), status="scheduled",
                             scheduled_date="2027-01-15", visit=visit.id)
        self.assertEqual(response.status_code, 400)