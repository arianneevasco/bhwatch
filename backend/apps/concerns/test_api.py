from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.activation.models import ResidentAccess
from apps.audit.models import AuditLog
from apps.households.models import Household
from apps.residents.models import Resident
from apps.visits.models import FollowUp


class RequestApiTests(APITestCase):
    def setUp(self):
        self.home = Household.objects.create(code="HH-TEST", purok=1)
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.anne = self.resident_user("anne", "head")
        self.ben = self.resident_user("ben", "child")

    def resident_user(self, name, relationship):
        resident = Resident.objects.create(
            household=self.home, first_name=name, last_name="Test",
            birthdate="1990-01-01", sex="female", relationship=relationship)
        user = User.objects.create_user(f"{name}@example.com", role="resident")
        ResidentAccess.objects.create(
            user=user, resident=resident, relationship="self",
            consent_given_at=timezone.now(), approved_by=self.bhw)
        return user

    def send(self, user=None, url="/api/me/concerns/", **changes):
        self.client.force_authenticate(user or self.anne)
        data = {"description": "Sample concern", "notice_accepted": True}
        return self.client.post(url, {**data, **changes})

    def move(self, pk, status, **extra):
        self.client.force_authenticate(self.bhw)
        return self.client.post(f"/api/concerns/{pk}/move/", {"status": status, **extra})

    def mine(self):
        self.client.force_authenticate(self.anne)
        return self.client.get("/api/me/concerns/").json()

    def test_resident_and_household_come_from_the_login(self):
        response = self.send(resident=999, household=999, status="completed")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["resident_name"], "anne Test")
        self.assertEqual(response.json()["status"], "submitted")

    def test_emergency_notice_is_required(self):
        self.assertEqual(self.send(notice_accepted=False).status_code, 400)

    def test_past_preferred_date_is_refused(self):
        response = self.send(url="/api/me/visit-requests/",
                             reason="Check", preferred_date="2000-01-01")
        self.assertEqual(response.status_code, 400)

    def test_resident_sees_only_own_requests(self):
        self.send(self.ben)
        self.assertEqual(self.mine(), [])

    def test_resident_cannot_handle_requests(self):
        pk = self.send().json()["id"]
        response = self.client.post(f"/api/concerns/{pk}/move/", {"status": "under_review"})
        self.assertEqual(response.status_code, 403)

    def test_bhw_cannot_send_as_a_resident(self):
        self.assertEqual(self.send(self.bhw).status_code, 403)

    def test_accepting_creates_a_linked_follow_up(self):
        pk = self.send().json()["id"]
        self.move(pk, "under_review")
        self.move(pk, "accepted")
        follow_up = FollowUp.objects.get()
        follow_up.move_to("scheduled", "2027-02-01")
        follow_up.save()
        self.assertEqual(self.mine()[0]["status"], "accepted")
        self.assertEqual(self.mine()[0]["scheduled_date"], "2027-02-01")

    def test_decline_reason_is_shown_to_the_resident(self):
        pk = self.send().json()["id"]
        self.move(pk, "under_review")
        self.move(pk, "declined", decline_reason="Already handled")
        self.assertEqual(self.mine()[0]["decline_reason"], "Already handled")

    def test_too_long_decline_reason_is_refused(self):
        pk = self.send().json()["id"]
        self.move(pk, "under_review")
        self.assertEqual(self.move(pk, "declined", decline_reason="x" * 301).status_code, 400)

    def test_audit_entry_fits_the_database_columns(self):
        pk = self.send().json()["id"]
        self.move(pk, "under_review")
        # SQLite ignores length limits but PostgreSQL does not, so check here.
        AuditLog.objects.first().full_clean()
