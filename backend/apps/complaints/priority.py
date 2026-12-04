from django.utils import timezone

CATEGORY_WEIGHTS = {
    "pothole": 22,
    "garbage": 14,
    "drainage": 18,
    "water_leakage": 24,
    "streetlight": 12,
    "infrastructure": 15,
}


def score_complaint(complaint, now=None):
    """Return a transparent urgency score and the rules that contributed to it."""
    now = now or timezone.now()
    score = CATEGORY_WEIGHTS.get(complaint.category, 10)
    reasons = [f"Category base weight: {score}"]
    age_hours = (now - complaint.created_at).total_seconds() / 3600
    if age_hours >= 72:
        score += 30
        reasons.append("Open for at least 72 hours: +30")
    elif age_hours >= 24:
        score += 15
        reasons.append("Open for at least 24 hours: +15")
    if complaint.due_at and complaint.due_at < now and complaint.status not in {"resolved", "rejected"}:
        score += 25
        reasons.append("Past due date: +25")
    if complaint.status in {"disputed", "reopened"}:
        score += 10
        reasons.append("Reopened or disputed: +10")
    return {"score": min(score, 100), "reasons": reasons, "method": "rule_based_v1"}
