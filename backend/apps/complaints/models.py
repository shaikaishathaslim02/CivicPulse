from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Complaint(models.Model):
    class Category(models.TextChoices):
        POTHOLE = "pothole", "Pothole"
        GARBAGE = "garbage", "Garbage"
        DRAINAGE = "drainage", "Drainage"
        WATER_LEAKAGE = "water_leakage", "Water leakage"
        STREETLIGHT = "streetlight", "Streetlight"
        INFRASTRUCTURE = "infrastructure", "Other infrastructure"

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        TRIAGED = "triaged", "Triaged"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        REPAIR_SUBMITTED = "repair_submitted", "Repair submitted for verification"
        RESOLVED = "resolved", "Resolved"
        DISPUTED = "disputed", "Closure disputed"
        REOPENED = "reopened", "Reopened"
        REJECTED = "rejected", "Rejected"

    title = models.CharField(max_length=160)
    description = models.TextField(max_length=3000)
    category = models.CharField(max_length=24, choices=Category.choices)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.SUBMITTED)
    photo = models.ImageField(upload_to="complaints/reports/%Y/%m/", blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    address = models.CharField(max_length=255, blank=True)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="complaints")
    department = models.CharField(max_length=100, blank=True)
    assigned_worker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_complaints")
    repair_photo = models.ImageField(upload_to="complaints/repairs/%Y/%m/", blank=True, null=True)
    repair_notes = models.TextField(max_length=2000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    due_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("status", "category")),
            models.Index(fields=("latitude", "longitude")),
            models.Index(fields=("department", "status")),
        ]

    @property
    def is_overdue(self):
        if not self.due_at:
            return False
        return self.due_at < timezone.now() and self.status not in {self.Status.RESOLVED, self.Status.REJECTED}

    def __str__(self):
        return f"CP-{self.pk}: {self.title}"


class ComplaintStatusHistory(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24, choices=Complaint.Status.choices)
    note = models.CharField(max_length=500, blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="status_changes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")


class ComplaintAuditEvent(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="audit_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="civic_audit_events")
    action = models.CharField(max_length=40)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "id")


class DuplicateSuggestion(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="duplicate_suggestions")
    suggested_duplicate = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="duplicate_of")
    similarity_score = models.FloatField(default=0.0)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-similarity_score", "-created_at")

    def __str__(self):
        return f"Duplicate suggestion for {self.complaint_id} -> {self.suggested_duplicate_id}"
