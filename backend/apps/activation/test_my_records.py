from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.households.models import Household
from apps.measurements.models import HealthMeasurement
from apps.residents.models import Resident
from apps.visits.models import FollowUp

from .models import ResidentAccess

URL = "/api/me/records/"


class MyRecordsTests(APITestCase):
    def setUp(self):
        home = Household.objects.create(code="HH-TEST", purok=1)
        self.bhw = User.objects.create_user("bhw@example.com", role="bhw")
        self.user = User.objects.create_user("r@example.com", role="resident")
        self.mine = self.person(home, "Mine", "head", 61)
        self.other = self.person(home, "Other", "child", 99)
        self.access = ResidentAccess.objects.create(
            user=self.user, resident=self.mine, relationship="self",
            consent_given_at=timezone.now(), approved_by=self.bhw)
        FollowUp.objects.create(
            household=home, reason="Private reason", recorded_by=self.bhw)
        self.client.force_authenticate(self.user)

    def person(self, home, name, relationship, weight):
        resident = Resident.objects.create(
            household=home, first_name=name, last_name="Person",
            birthdate="1990-01-01", sex="female", relationship=relationship)
        HealthMeasurement.objects.create(
            resident=resident, weight_kg=weight, recorded_by=self.bhw)
        return resident

    def test_sees_only_own_record(self):
        records = self.client.get(URL).json()
        self.assertEqual([r["name"] for r in records], ["Mine Person"])
        self.assertEqual(len(records[0]["measurements"]), 1)
        self.assertNotIn("Other", str(records))

    def test_follow_up_reason_is_not_shown(self):
        records = self.client.get(URL).json()
        self.assertEqual(records[0]["follow_ups"][0]["status"], "pending")
        self.assertNotIn("Private reason", str(records))

    def test_revoked_access_shows_nothing(self):
        self.access.revoked_at = timezone.now()
        self.access.save()
        self.assertEqual(self.client.get(URL).json(), [])

    def test_bhw_cannot_use_the_resident_address(self):
        self.client.force_authenticate(self.bhw)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_visitor_is_refused(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_resident_cannot_open_another_residents_data(self):
        for url in [f"/api/residents/{self.other.id}/measurements/",
                    f"/api/residents/{self.other.id}/conditions/",
                    "/api/households/"]:
            self.assertEqual(self.client.get(url).status_code, 403, url)