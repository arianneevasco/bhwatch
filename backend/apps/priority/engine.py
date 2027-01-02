from datetime import date

from django.conf import settings
from django.utils import timezone

from apps.households.models import Household

from .models import PriorityRule

OPEN_REQUEST = {"submitted", "under_review", "accepted"}
OPEN_FOLLOW_UP = {"pending", "scheduled", "visited"}


def active_rules():
    rules = PriorityRule.objects.filter(active=True)
    if not settings.ALLOW_TEST_RULES:
        rules = rules.exclude(is_test=True)
    return list(rules)


def latest_has_alert(resident, field, wanted):
    """Did this resident's most recent value of `field` raise a wanted alert?"""
    readings = [m for m in resident.measurements.all()
                if getattr(m, field) is not None]
    if not readings:
        return False
    return any(
        wanted(alert.rule) for alert in readings[-1].alerts.all()
        if settings.ALLOW_TEST_RULES or not alert.rule.is_test)


def blood_pressure_alert(resident, comparison):
    return latest_has_alert(
        resident, "systolic",
        lambda rule: rule.metric in ("systolic", "diastolic")
        and rule.comparison == comparison)


def open_requests(items):
    return [item for item in items if item.status in OPEN_REQUEST]


def names_for(rule, household, last_visit):
    """Return None if the rule does not apply, else the residents behind it."""
    members = household.residents.all()
    kind = rule.criterion

    if kind == "high_bp":
        found = [r for r in members if blood_pressure_alert(r, "at_least")]
    elif kind == "low_bp":
        found = [r for r in members if blood_pressure_alert(r, "below")]
    elif kind == "abnormal_bmi":
        found = [r for r in members if latest_has_alert(
            r, "bmi", lambda a: a.metric == "bmi")]
    elif kind == "condition":
        found = [r for r in members if r.conditions.all()]
    elif kind == "concern":
        found = [i.resident for i in open_requests(household.concerns.all())]
    elif kind == "visit_request":
        found = [i.resident for i in open_requests(household.homevisitrequests.all())]
    elif kind == "follow_up":
        # Skip follow-ups whose concern or request is still open: already counted.
        waiting = any(
            f.status in OPEN_FOLLOW_UP
            and not open_requests(f.concerns.all())
            and not open_requests(f.homevisitrequests.all())
            for f in household.follow_ups.all())
        return [] if waiting else None
    else:  # no_recent_visit
        overdue = (last_visit is None
                   or (timezone.localdate() - last_visit).days > rule.days)
        return [] if overdue else None

    return sorted({str(resident) for resident in found}) if found else None


def rank_households():
    rules = active_rules()
    households = Household.objects.prefetch_related(
        "visits", "follow_ups__concerns", "follow_ups__homevisitrequests",
        "concerns__resident", "homevisitrequests__resident",
        "residents__conditions", "residents__measurements__alerts__rule")

    results = []
    for household in households:
        last_visit = max((v.date for v in household.visits.all()), default=None)
        breakdown = []
        for rule in rules:
            names = names_for(rule, household, last_visit)
            if names is not None:
                breakdown.append({
                    "criterion": rule.get_criterion_display(),
                    "points": rule.points, "residents": names,
                    "is_test": rule.is_test})
        results.append({
            "id": household.id, "code": household.code, "purok": household.purok,
            "last_visit": last_visit, "breakdown": breakdown,
            "score": sum(line["points"] for line in breakdown)})

    # Highest score first; ties go to the longest wait (never visited first).
    results.sort(key=lambda r: (-r["score"], r["last_visit"] or date.min, r["code"]))
    return results