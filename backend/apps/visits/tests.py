from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from .models import FollowUp


class FollowUpRuleTests(SimpleTestCase):
    def assert_refused(self, follow_up, status, **extra):
        before = follow_up.status
        with self.assertRaises(ValidationError):
            follow_up.move_to(status, **extra)
        self.assertEqual(follow_up.status, before)

    def test_moves_forward_one_step_at_a_time(self):
        follow_up = FollowUp()
        follow_up.move_to("scheduled", scheduled_date="2026-01-15")
        for status in ["visited", "resolved", "closed"]:
            follow_up.move_to(status)
        self.assertEqual(follow_up.status, "closed")

    def test_cannot_skip_a_step(self):
        self.assert_refused(FollowUp(), "visited")

    def test_cannot_go_backwards(self):
        self.assert_refused(FollowUp(status="visited"), "scheduled")

    def test_scheduled_needs_a_date(self):
        self.assert_refused(FollowUp(), "scheduled")

    def test_closing_early_needs_a_reason(self):
        self.assert_refused(FollowUp(), "closed", close_reason="   ")
        follow_up = FollowUp()
        follow_up.move_to("closed", close_reason="Resident moved away")
        self.assertEqual(follow_up.status, "closed")

    def test_closed_cannot_change(self):
        self.assert_refused(FollowUp(status="closed"), "resolved")