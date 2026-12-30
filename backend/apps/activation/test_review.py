from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.households.models import Household
from apps.residents.models import Resident

from .models import ActivationCode, ActivationRequest, ResidentAccess

PASSWORD = "Test-only-pass-123"


@patch("apps.activation.storage.delete")
class ReviewTests(APITestCase):
    def setUp(self):
        home = Household.objects.create(code="HH-TEST", purok=1)
        resident = Resident.objects.create(
            household=home, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        _, code = ActivationCode.issue(resident, self.bhw)
        self.item = ActivationRequest.objects.create(
            resident=resident, code=code, email="new@example.com",
            password_hash=make_password(PASSWORD), consent_given_at=timezone.now(),
            id_file="activation/a.jpg", certificate_file="activation/b.jpg")
        self.client.force_authenticate(self.bhw)

    def review(self, action):
        # Runs the "after saving" file deletion inside the test.
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(f"/api/activations/{self.item.pk}/{action}/")

    def test_resident_account_cannot_see_requests(self, delete):
        other = User.objects.create_user("r@example.com", role="resident")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get("/api/activations/").status_code, 403)

    def test_bhw_sees_pending_requests(self, delete):
        response = self.client.get("/api/activations/")
        self.assertEqual(response.json()[0]["email"], "new@example.com")

    def test_approval_creates_a_working_account(self, delete):
        self.assertEqual(self.review("approve").status_code, 200)
        user = User.objects.get(email="new@example.com")
        self.assertEqual(user.role, "resident")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(ResidentAccess.objects.get().user, user)
        self.item.refresh_from_db()
        self.assertEqual((self.item.password_hash, self.item.id_file), ("", ""))
        self.assertEqual(delete.call_count, 2)

    def test_rejection_creates_no_account(self, delete):
        self.review("reject")
        self.assertFalse(User.objects.filter(email="new@example.com").exists())
        self.assertEqual(delete.call_count, 2)

    def test_cannot_review_twice(self, delete):
        self.review("reject")
        self.assertEqual(self.review("approve").status_code, 400)

    def test_failed_deletion_keeps_the_file_name(self, delete):
        delete.side_effect = OSError("storage is down")
        with self.assertLogs("apps.activation.review", "ERROR"):
            self.assertEqual(self.review("reject").status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.id_file, "activation/a.jpg")

    @patch("apps.activation.storage.read", return_value=b"sample")
    def test_viewing_a_document_is_logged(self, read, delete):
        response = self.client.get(f"/api/activations/{self.item.pk}/file/id/")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(AuditLog.objects.get().action, "VIEW")