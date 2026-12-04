from django.urls import path

from .views import AnalyticsSummaryView, PreventiveRecommendationsView, RecurringLocationsView

urlpatterns = [
    path("analytics/summary/", AnalyticsSummaryView.as_view(), name="analytics-summary"),
    path("analytics/recurring-locations/", RecurringLocationsView.as_view(), name="analytics-recurring-locations"),
    path("analytics/recommendations/", PreventiveRecommendationsView.as_view(), name="analytics-recommendations"),
]
