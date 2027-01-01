from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from .models import Concern, HomeVisitRequest


class RequestRuleTests(SimpleTestCase):
    def assert_refused(self, item, status, **extra):
        before = item.status
        with self.assertRaises(ValidationError):
            item.move_to(status, **extra)
        self.assertEqual(item.status, before)

    def test_normal_path(self):
        item = Concern()
        for status in ["under_review", "accepted", "completed"]:
            item.move_to(status)
        self.assertEqual(item.status, "completed")

    def test_review_cannot_be_skipped(self):
        self.assert_refused(Concern(), "accepted")

    def test_declining_needs_a_reason(self):
        item = HomeVisitRequest(status="under_review")
        self.assert_refused(item, "declined", decline_reason="  ")
        item.move_to("declined", decline_reason="Already scheduled")
        self.assertEqual(item.status, "declined")

    def test_declined_is_final(self):
        self.assert_refused(Concern(status="declined"), "completed")

    def test_completed_is_final(self):
        self.assert_refused(Concern(status="completed"), "under_review")

    def test_cannot_go_backwards(self):
        self.assert_refused(Concern(status="accepted"), "under_review")