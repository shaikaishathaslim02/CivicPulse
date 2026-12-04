from collections import defaultdict

from django.db.models import Count, Q
from rest_framework import permissions, views
from rest_framework.response import Response

from apps.accounts.models import User
from apps.complaints.models import Complaint
from apps.complaints.priority import score_complaint


class AnalyticsSummaryView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        queryset = Complaint.objects.all()
        user = request.user

        if user.role == User.Role.CITIZEN:
            queryset = queryset.filter(reporter=user)
        elif user.role == User.Role.WORKER:
            queryset = queryset.filter(Q(reporter=user) | Q(assigned_worker=user)).distinct()

        counts = queryset.values("status").annotate(total=Count("id"))
        status_summary = {item["status"]: item["total"] for item in counts}

        return Response(
            {
                "total_complaints": queryset.count(),
                "open_complaints": queryset.exclude(status__in=[Complaint.Status.RESOLVED, Complaint.Status.REJECTED]).count(),
                "status_summary": status_summary,
                "category_breakdown": list(queryset.values("category").annotate(total=Count("id")).order_by("-total")),
            }
        )


class RecurringLocationsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        queryset = Complaint.objects.all()
        if request.user.role == User.Role.CITIZEN:
            queryset = queryset.filter(reporter=request.user)
        elif request.user.role == User.Role.WORKER:
            queryset = queryset.filter(Q(reporter=request.user) | Q(assigned_worker=request.user)).distinct()

        locations = defaultdict(int)
        for complaint in queryset:
            key = (float(complaint.latitude), float(complaint.longitude))
            locations[key] += 1

        data = [
            {
                "latitude": latitude,
                "longitude": longitude,
                "incident_count": count,
                "label": f"Repeated civic issue ({count} reports)",
            }
            for (latitude, longitude), count in sorted(locations.items(), key=lambda item: (-item[1], item[0]))[:10]
        ]
        return Response({"locations": data, "simulated": True})


class PreventiveRecommendationsView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        queryset = Complaint.objects.all()
        if request.user.role == User.Role.CITIZEN:
            queryset = queryset.filter(reporter=request.user)
        elif request.user.role == User.Role.WORKER:
            queryset = queryset.filter(Q(reporter=request.user) | Q(assigned_worker=request.user)).distinct()

        category_counts = defaultdict(int)
        for complaint in queryset:
            category_counts[complaint.category] += 1

        recommendations = []
        for category, count in sorted(category_counts.items(), key=lambda item: (-item[1], item[0])):
            priority = score_complaint(queryset.filter(category=category).order_by("-created_at").first()) if queryset.filter(category=category).exists() else {"score": 0, "reasons": ["No recent reports"]}
            recommendations.append(
                {
                    "category": category,
                    "report_count": count,
                    "priority_score": priority["score"],
                    "reason": "Rule-based fallback: recurring complaints in the same category justify preventive inspection.",
                    "action": f"Schedule proactive inspection and maintenance for {category.replace('_', ' ')} hotspots.",
                    "simulated": True,
                }
            )

        return Response({"recommendations": recommendations[:5], "simulated": True})
