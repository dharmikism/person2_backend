from django.urls import path

from .views import (
    HODAssignmentCreateView,
    HODAssignmentListView,
    HODDashboardSummaryView,
    HODDecisionView,
    HODSubmissionLogsView,
    HODSubmittedQueueView,
    HODReviewHistoryView,
    HODReviewPendingView,
)

urlpatterns = [
    path('hod/assignments/', HODAssignmentListView.as_view(), name='hod-assignment-list'),
    path('hod/assignments/assign/', HODAssignmentCreateView.as_view(), name='hod-assignment-create'),
    path('hod/review/submitted/', HODSubmittedQueueView.as_view(), name='hod-review-submitted'),
    path('hod/review/pending/', HODReviewPendingView.as_view(), name='hod-review-pending'),
    path('hod/review/history/', HODReviewHistoryView.as_view(), name='hod-review-history'),
    path('hod/review/<int:submission_id>/decision/', HODDecisionView.as_view(), name='hod-decision'),
    path('hod/review/<int:submission_id>/logs/', HODSubmissionLogsView.as_view(), name='hod-submission-logs'),
    path('hod/dashboard/summary/', HODDashboardSummaryView.as_view(), name='hod-dashboard-summary'),
]
