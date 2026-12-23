from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from .models import User
from .permissions import IsBHW


class BhwOnlyView(APIView):
    permission_classes = [IsBHW]

    def get(self, request):
        return Response({"ok": True})


class IsBhwTests(TestCase):
    def status_for(self, role=None):
        request = APIRequestFactory().get("/test/")
        if role:
            user = User.objects.create_user(f"{role}@example.com", role=role)
            force_authenticate(request, user=user)
        return BhwOnlyView.as_view()(request).status_code

    def test_visitor_is_refused(self):
        self.assertEqual(self.status_for(), 403)

    def test_resident_is_refused(self):
        self.assertEqual(self.status_for(User.Role.RESIDENT), 403)

    def test_admin_is_refused(self):
        self.assertEqual(self.status_for(User.Role.ADMIN), 403)

    def test_bhw_is_allowed(self):
        self.assertEqual(self.status_for(User.Role.BHW), 200)