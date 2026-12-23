from django.test import Client, TestCase

from .models import User

PASSWORD = "Test-only-pass-123"


class LoginApiTests(TestCase):
    def setUp(self):
        User.objects.create_user("bhw@example.com", PASSWORD, role=User.Role.BHW)
        self.client = Client(enforce_csrf_checks=True)

    def get_token(self):
        self.client.get("/api/auth/csrf/")
        return self.client.cookies["csrftoken"].value

    def log_in(self, password=PASSWORD, token=None):
        return self.client.post(
            "/api/auth/login/",
            {"email": "bhw@example.com", "password": password},
            content_type="application/json",
            headers={"X-CSRFToken": token} if token else {},
        )

    def test_visitor_cannot_see_user_info(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)

    def test_login_without_csrf_token_is_refused(self):
        self.assertEqual(self.log_in().status_code, 403)

    def test_wrong_password_is_refused(self):
        response = self.log_in("wrong-password", self.get_token())
        self.assertEqual(response.status_code, 400)

    def test_login_then_logout(self):
        self.assertEqual(self.log_in(token=self.get_token()).status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").json()["role"], "bhw")
        token = self.client.cookies["csrftoken"].value  # changes at login
        response = self.client.post("/api/auth/logout/", headers={"X-CSRFToken": token})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)