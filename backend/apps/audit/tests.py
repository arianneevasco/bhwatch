from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import AuditLog

PASSWORD = "Test-only-pass-123"


class AuditLogTests(APITestCase):
    def setUp(self):
        self.bhw = User.objects.create_user("bhw@example.com", PASSWORD, role="bhw")

    def add_household(self, purok=1):
        self.client.force_authenticate(self.bhw)
        return self.client.post("/api/households/", {"code": "HH-TEST", "purok": purok})

    def test_creating_a_record_is_logged(self):
        household = self.add_household().json()
        entry = AuditLog.objects.get()
        self.assertEqual((entry.user, entry.action, entry.object_id),
                         (self.bhw, "POST", household["id"]))

    def test_refused_request_is_not_logged(self):
        self.add_household(purok=99)
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_reading_is_not_logged(self):
        self.client.force_authenticate(self.bhw)
        self.client.get("/api/households/")
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_follow_up_status_is_logged(self):
        household = self.add_household().json()["id"]
        follow_up = self.client.post(
            "/api/follow-ups/", {"household": household, "reason": "Check"}).json()
        self.client.post(f"/api/follow-ups/{follow_up['id']}/move/",
                         {"status": "closed", "close_reason": "Moved away"})
        self.assertEqual(AuditLog.objects.first().status, "closed")

    def test_login_and_logout_are_logged(self):
        self.client.post("/api/auth/login/",
                         {"email": "bhw@example.com", "password": PASSWORD})
        self.client.post("/api/auth/logout/")
        paths = set(AuditLog.objects.values_list("path", flat=True))
        self.assertEqual(paths, {"/api/auth/login/", "/api/auth/logout/"})

    def test_bhw_can_read_the_log(self):
        self.add_household()
        response = self.client.get("/api/audit-logs/")
        self.assertEqual(response.json()[0]["user"], "bhw@example.com")

    def test_resident_cannot_read_the_log(self):
        resident = User.objects.create_user("r@example.com", role="resident")
        self.client.force_authenticate(resident)
        self.assertEqual(self.client.get("/api/audit-logs/").status_code, 403)