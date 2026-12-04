from django.urls import path

from .views import (
    ComplaintAssignmentView,
    ComplaintDetailView,
    ComplaintListCreateView,
    ComplaintProgressView,
    complaint_duplicate_suggestions,
    complaint_overdue,
)

urlpatterns = [
    path("complaints/", ComplaintListCreateView.as_view(), name="complaint-list-create"),
    path("complaints/overdue/", complaint_overdue, name="complaint-overdue"),
    path("complaints/<int:pk>/assign/", ComplaintAssignmentView.as_view(), name="complaint-assign"),
    path("complaints/<int:pk>/progress/", ComplaintProgressView.as_view(), name="complaint-progress"),
    path("complaints/<int:pk>/duplicates/", complaint_duplicate_suggestions, name="complaint-duplicates"),
    path("complaints/<int:pk>/", ComplaintDetailView.as_view(), name="complaint-detail"),
]
