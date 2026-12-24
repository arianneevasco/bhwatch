from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household
from apps.residents.models import Resident

from .models import ActivationCode


class ActivationCodeTests(APITestCase):
    def setUp(self):
        self.home = Household.objects.create(code="HH-TEST", purok=1)
        self.log_in_as("bhw")

    def log_in_as(self, role):
        user = User.objects.create_user(f"{role}@example.com", role=role)
        self.client.force_authenticate(user)

    def issue(self, birthdate="1990-01-01", resident=None):
        resident = resident or Resident.objects.create(
            household=self.home, first_name="Test", last_name="Person",
            birthdate=birthdate, sex="female", relationship="other")
        return resident, self.client.post(f"/api/residents/{resident.id}/activation-code/")

    def test_resident_account_is_refused(self):
        self.log_in_as("resident")
        self.assertEqual(self.issue()[1].status_code, 403)

    def test_bhw_gets_a_code(self):
        response = self.issue()[1]
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.json()["code"]), 8)

    def test_code_is_not_stored_as_plain_text(self):
        code = self.issue()[1].json()["code"]
        stored = ActivationCode.objects.get().code_hash
        self.assertNotIn(code, stored)
        self.assertEqual(stored, ActivationCode.hash_code(code.lower()))

    def test_minor_is_refused(self):
        birthdate = timezone.localdate() - timedelta(days=365 * 10)
        self.assertEqual(self.issue(birthdate)[1].status_code, 400)
        self.assertEqual(ActivationCode.objects.count(), 0)

    def test_new_code_ends_the_old_one(self):
        resident, _ = self.issue()
        self.issue(resident=resident)
        usable = [c for c in ActivationCode.objects.all() if c.is_usable()]
        self.assertEqual(len(usable), 1)

    def test_expired_code_is_not_usable(self):
        self.issue()
        record = ActivationCode.objects.get()
        record.expires_at = timezone.now() - timedelta(minutes=1)
        self.assertFalse(record.is_usable())