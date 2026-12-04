from django.conf import settings
from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from apps.accounts.serializers import UserSerializer

from .models import Complaint, ComplaintAuditEvent, ComplaintStatusHistory, DuplicateSuggestion


class ComplaintStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplaintStatusHistory
        fields = ("id", "from_status", "to_status", "note", "changed_by", "created_at")
        read_only_fields = fields


class ComplaintAuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplaintAuditEvent
        fields = ("id", "actor", "action", "details", "created_at")
        read_only_fields = fields


class DuplicateSuggestionSerializer(serializers.ModelSerializer):
    suggested_duplicate = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = DuplicateSuggestion
        fields = ("id", "suggested_duplicate", "similarity_score", "reason", "created_at")
        read_only_fields = fields


class ComplaintSerializer(serializers.ModelSerializer):
    reporter = UserSerializer(read_only=True)
    assigned_worker = UserSerializer(read_only=True)
    priority_score = serializers.SerializerMethodField()
    status_history = ComplaintStatusHistorySerializer(many=True, read_only=True)
    audit_events = ComplaintAuditEventSerializer(many=True, read_only=True)
    duplicate_suggestions = DuplicateSuggestionSerializer(many=True, read_only=True)
    photo = serializers.ImageField(
        required=False,
        allow_null=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )
    repair_photo = serializers.ImageField(
        required=False,
        allow_null=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )

    class Meta:
        model = Complaint
        fields = (
            "id",
            "title",
            "description",
            "category",
            "status",
            "photo",
            "latitude",
            "longitude",
            "address",
            "reporter",
            "department",
            "assigned_worker",
            "repair_photo",
            "repair_notes",
            "created_at",
            "updated_at",
            "due_at",
            "priority_score",
            "status_history",
            "audit_events",
            "duplicate_suggestions",
        )
        read_only_fields = (
            "id",
            "reporter",
            "assigned_worker",
            "created_at",
            "updated_at",
            "priority_score",
            "status_history",
            "audit_events",
            "duplicate_suggestions",
        )

    def validate(self, attrs):
        title = attrs.get("title") or getattr(self.instance, "title", "")
        description = attrs.get("description") or getattr(self.instance, "description", "")
        if len(title.strip()) < 4:
            raise serializers.ValidationError({"title": "Title must contain at least 4 characters."})
        if len(description.strip()) < 10:
            raise serializers.ValidationError({"description": "Description must contain at least 10 characters."})
        return attrs

    def validate_photo(self, value):
        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        if value and value.size > max_bytes:
            raise serializers.ValidationError(f"The photo must be {settings.MAX_UPLOAD_MB} MB or smaller.")
        return value

    def validate_repair_photo(self, value):
        max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
        if value and value.size > max_bytes:
            raise serializers.ValidationError(f"The repair photo must be {settings.MAX_UPLOAD_MB} MB or smaller.")
        return value

    def get_priority_score(self, obj):
        from .priority import score_complaint

        return score_complaint(obj)["score"]

    def create(self, validated_data):
        request = self.context.get("request")
        if request is not None:
            validated_data["reporter"] = request.user
            validated_data["department"] = validated_data.get("department") or getattr(request.user, "department", "")
        return super().create(validated_data)
