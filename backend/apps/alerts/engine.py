from django.conf import settings

from .models import Alert, AlertRule


def age_on(birthdate, day):
    before_birthday = (day.month, day.day) < (birthdate.month, birthdate.day)
    return day.year - birthdate.year - (1 if before_birthday else 0)


def evaluate(measurement):
    """Create alerts for one saved reading and return them."""
    resident = measurement.resident
    age = age_on(resident.birthdate, measurement.date_recorded)
    rules = AlertRule.objects.filter(active=True)
    if not settings.ALLOW_TEST_RULES:
        rules = rules.exclude(is_test=True)

    strictest = {}
    for rule in rules:
        value = getattr(measurement, rule.metric)
        if value is None or not rule.covers_age(age) or not rule.is_met(value):
            continue
        # Keep one rule per measurement and direction: the strictest one met.
        key = (rule.metric, rule.comparison)
        best = strictest.get(key)
        higher = rule.comparison == AlertRule.Comparison.AT_LEAST
        if best is None or (rule.limit > best.limit if higher else rule.limit < best.limit):
            strictest[key] = rule

    return [
        Alert.objects.create(
            resident=resident, measurement=measurement, rule=rule,
            value=getattr(measurement, rule.metric))
        for rule in strictest.values()
    ]


def metrics_without_rule(measurement):
    """Recorded values that no active rule for this age could check."""
    age = age_on(measurement.resident.birthdate, measurement.date_recorded)
    rules = AlertRule.objects.filter(active=True)
    if not settings.ALLOW_TEST_RULES:
        rules = rules.exclude(is_test=True)
    covered = {rule.metric for rule in rules if rule.covers_age(age)}
    return [
        metric.label for metric in AlertRule.Metric
        if getattr(measurement, metric.value) is not None
        and metric.value not in covered
    ]