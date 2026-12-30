from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.households.models import Household
from apps.residents.models import Resident

from .models import ActivationCode, ActivationRequest

URL = "/api/auth/activate/"
FAKE_JPG = b"\xff\xd8\xff" + b"fake sample image"


@patch("apps.activation.storage.delete")
@patch("apps.activation.storage.save")
class SubmissionTests(APITestCase):
    def setUp(self):
        cache.clear()  # resets the request limit between tests
        home = Household.objects.create(code="HH-TEST", purok=1)
        resident = Resident.objects.create(
            household=home, first_name="Test", last_name="Person",
            birthdate="1990-01-01", sex="female", relationship="head")
        bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.code, self.record = ActivationCode.issue(resident, bhw)

    def submit(self, client=None, **changes):
        data = {"code": self.code, "email": "new@example.com",
                "password": "Test-only-pass-123", "consent": True,
                "id_file": SimpleUploadedFile("id.jpg", FAKE_JPG),
                "certificate_file": SimpleUploadedFile("cert.jpg", FAKE_JPG)}
        return (client or self.client).post(URL, {**data, **changes}, format="multipart")

    def test_valid_request_waits_for_review(self, save, delete):
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(ActivationRequest.objects.get().status, "pending")
        self.assertFalse(User.objects.filter(email="new@example.com").exists())
        self.assertEqual(save.call_count, 2)

    def test_password_is_not_stored_as_plain_text(self, save, delete):
        self.submit()
        self.assertNotIn("Test-only-pass-123",
                         ActivationRequest.objects.get().password_hash)

    def test_code_works_only_once(self, save, delete):
        self.submit()
        self.assertEqual(self.submit(email="other@example.com").status_code, 400)

    def test_wrong_code_uploads_nothing(self, save, delete):
        self.assertEqual(self.submit(code="WRONG234").status_code, 400)
        save.assert_not_called()

    def test_expired_code_is_refused(self, save, delete):
        ActivationCode.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.submit().status_code, 400)

    def test_file_that_is_not_an_image_is_refused(self, save, delete):
        fake = SimpleUploadedFile("id.jpg", b"this is only text")
        self.assertEqual(self.submit(id_file=fake).status_code, 400)

    def test_consent_is_required(self, save, delete):
        self.assertEqual(self.submit(consent=False).status_code, 400)

    def test_csrf_token_is_required(self, save, delete):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.submit(client=client).status_code, 403)

    def test_repeated_attempts_are_limited(self, save, delete):
        for _ in range(10):
            self.submit(code="WRONG234")
        self.assertEqual(self.submit().status_code, 429)