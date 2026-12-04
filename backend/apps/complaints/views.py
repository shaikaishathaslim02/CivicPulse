from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User

from .models import Complaint, ComplaintAuditEvent, ComplaintStatusHistory, DuplicateSuggestion
from .permissions import IsAdminOrAssignedWorker, IsCivicAdmin, IsReporterOrAdmin
from .serializers import ComplaintSerializer


class ComplaintListCreateView(generics.ListCreateAPIView):
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["category", "status", "department"]
    search_fields = ["title", "description", "address"]
    ordering_fields = ["created_at", "due_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = Complaint.objects.select_related("reporter", "assigned_worker").prefetch_related("status_history", "audit_events", "duplicate_suggestions")
        user = self.request.user

        if user.role == User.Role.ADMIN:
            return queryset
        if user.role == User.Role.WORKER:
            return queryset.filter(Q(reporter=user) | Q(assigned_worker=user)).distinct()
        return queryset.filter(reporter=user)

    def perform_create(self, serializer):
        complaint = serializer.save(reporter=self.request.user)
        ComplaintAuditEvent.objects.create(
            complaint=complaint,
            actor=self.request.user,
            action="created",
            details={"source": "citizen_portal"},
        )


class ComplaintDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, IsReporterOrAdmin]
    queryset = Complaint.objects.select_related("reporter", "assigned_worker").prefetch_related("status_history", "audit_events", "duplicate_suggestions")

    def get_queryset(self):
        queryset = Complaint.objects.select_related("reporter", "assigned_worker").prefetch_related("status_history", "audit_events", "duplicate_suggestions")
        user = self.request.user

        if user.role == User.Role.ADMIN:
            return queryset
        if user.role == User.Role.WORKER:
            return queryset.filter(Q(reporter=user) | Q(assigned_worker=user)).distinct()
        return queryset.filter(reporter=user)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        old_status = instance.status
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()

        if old_status != updated.status:
            ComplaintStatusHistory.objects.create(
                complaint=updated,
                from_status=old_status,
                to_status=updated.status,
                note=request.data.get("status_note", ""),
                changed_by=request.user,
            )

        ComplaintAuditEvent.objects.create(
            complaint=updated,
            actor=request.user,
            action="updated",
            details={"old_status": old_status, "new_status": updated.status, "changes": request.data},
        )
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user.role != User.Role.ADMIN:
            return Response({"detail": "Only admins can delete complaints."}, status=status.HTTP_403_FORBIDDEN)
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ComplaintAssignmentView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsCivicAdmin]

    def patch(self, request, pk, *args, **kwargs):
        complaint = get_object_or_404(Complaint, pk=pk)
        complaint.department = request.data.get("department", complaint.department)
        if "assigned_worker" in request.data:
            worker_id = request.data.get("assigned_worker")
            if worker_id and not User.objects.filter(pk=worker_id, role=User.Role.WORKER).exists():
                return Response({"assigned_worker": "Choose an existing field worker."}, status=status.HTTP_400_BAD_REQUEST)
            complaint.assigned_worker_id = worker_id or None

        old_status = complaint.status
        new_status = request.data.get("status", old_status)
        if new_status not in Complaint.Status.values:
            return Response({"status": "Choose a valid complaint status."}, status=status.HTTP_400_BAD_REQUEST)
        complaint.status = new_status
        complaint.save()

        if old_status != new_status:
            ComplaintStatusHistory.objects.create(
                complaint=complaint,
                from_status=old_status,
                to_status=new_status,
                note=request.data.get("status_note", ""),
                changed_by=request.user,
            )

        ComplaintAuditEvent.objects.create(
            complaint=complaint,
            actor=request.user,
            action="assignment_update",
            details={"department": complaint.department, "assigned_worker": complaint.assigned_worker_id, "status": complaint.status},
        )
        return Response(ComplaintSerializer(complaint, context={"request": request}).data)


class ComplaintProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminOrAssignedWorker]

    def patch(self, request, pk, *args, **kwargs):
        complaint = get_object_or_404(Complaint, pk=pk)
        new_status = request.data.get("status")
        user = request.user
        is_admin = user.role == User.Role.ADMIN
        is_assigned_worker = user.role == User.Role.WORKER and complaint.assigned_worker_id == user.id
        is_reporter_responding_to_repair = (
            user.role == User.Role.CITIZEN
            and complaint.reporter_id == user.id
            and (
                complaint.status == Complaint.Status.REPAIR_SUBMITTED
                and new_status in {Complaint.Status.RESOLVED, Complaint.Status.DISPUTED}
                or complaint.status == Complaint.Status.RESOLVED
                and new_status == Complaint.Status.DISPUTED
            )
        )

        if not (is_admin or is_assigned_worker or is_reporter_responding_to_repair):
            return Response({"detail": "You do not have permission to update this complaint."}, status=status.HTTP_403_FORBIDDEN)

        if user.role == User.Role.WORKER and new_status in {
            Complaint.Status.RESOLVED,
            Complaint.Status.DISPUTED,
        }:
            return Response(
                {"detail": "Only the reporter or an administrator can verify or dispute a submitted repair."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if new_status not in Complaint.Status.values:
            return Response({"status": "A valid complaint status is required."}, status=status.HTTP_400_BAD_REQUEST)

        transitions = {
            Complaint.Status.SUBMITTED: {Complaint.Status.TRIAGED, Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS},
            Complaint.Status.TRIAGED: {Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS},
            Complaint.Status.ASSIGNED: {Complaint.Status.IN_PROGRESS},
            Complaint.Status.IN_PROGRESS: {Complaint.Status.REPAIR_SUBMITTED},
            Complaint.Status.REPAIR_SUBMITTED: {Complaint.Status.RESOLVED, Complaint.Status.DISPUTED},
            Complaint.Status.RESOLVED: {Complaint.Status.DISPUTED, Complaint.Status.REOPENED},
            Complaint.Status.DISPUTED: {Complaint.Status.REOPENED},
            Complaint.Status.REOPENED: {Complaint.Status.ASSIGNED, Complaint.Status.IN_PROGRESS},
        }
        if new_status not in transitions.get(complaint.status, set()):
            return Response({"detail": "That status transition is not allowed."}, status=status.HTTP_400_BAD_REQUEST)

        repair_photo = request.data.get("repair_photo")
        submitting_repair = (
            complaint.status == Complaint.Status.IN_PROGRESS
            and new_status == Complaint.Status.REPAIR_SUBMITTED
        )
        if submitting_repair and not repair_photo and not complaint.repair_photo:
            return Response(
                {"repair_photo": "Upload a repair photo as proof before submitting this repair for verification."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated_repair_photo = None
        if repair_photo:
            photo_serializer = ComplaintSerializer(
                complaint,
                data={"repair_photo": repair_photo},
                partial=True,
                context={"request": request},
            )
            photo_serializer.is_valid(raise_exception=True)
            validated_repair_photo = photo_serializer.validated_data["repair_photo"]

        old_status = complaint.status
        complaint.status = new_status
        complaint.repair_notes = request.data.get("repair_notes", complaint.repair_notes)
        if validated_repair_photo:
            complaint.repair_photo = validated_repair_photo
        complaint.save()

        ComplaintStatusHistory.objects.create(
            complaint=complaint,
            from_status=old_status,
            to_status=new_status,
            note=request.data.get("status_note", ""),
            changed_by=user,
        )
        ComplaintAuditEvent.objects.create(
            complaint=complaint,
            actor=user,
            action="progress_update",
            details={"old_status": old_status, "new_status": new_status},
        )

        return Response(ComplaintSerializer(complaint, context={"request": request}).data)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def complaint_duplicate_suggestions(request, pk):
    visible = Complaint.objects.all()
    if request.user.role == User.Role.CITIZEN:
        visible = visible.filter(reporter=request.user)
    elif request.user.role == User.Role.WORKER:
        visible = visible.filter(Q(reporter=request.user) | Q(assigned_worker=request.user)).distinct()

    complaint = get_object_or_404(visible, pk=pk)
    queryset = visible.filter(category=complaint.category).exclude(pk=complaint.pk)
    suggestions = []
    for candidate in queryset:
        distance = abs(float(complaint.latitude) - float(candidate.latitude)) + abs(float(complaint.longitude) - float(candidate.longitude))
        if distance < 0.05:
            suggestions.append(
                {
                    "id": candidate.id,
                    "title": candidate.title,
                    "address": candidate.address,
                    "similarity_score": round(max(0.0, 1 - distance / 0.05), 2),
                    "reason": "Same category and nearby location detected by the rule-based duplicate check.",
                }
            )
    return Response({"complaint_id": complaint.id, "suggestions": suggestions, "simulated": True})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def complaint_overdue(request):
    queryset = Complaint.objects.filter(
        due_at__lt=timezone.now(),
    ).exclude(status__in=[Complaint.Status.RESOLVED, Complaint.Status.REJECTED])
    if request.user.role == User.Role.CITIZEN:
        queryset = queryset.filter(reporter=request.user)
    elif request.user.role == User.Role.WORKER:
        queryset = queryset.filter(Q(reporter=request.user) | Q(assigned_worker=request.user)).distinct()
    data = []
    for complaint in queryset:
        data.append({"id": complaint.id, "title": complaint.title, "due_at": complaint.due_at, "status": complaint.status})
    return Response({"results": data})
