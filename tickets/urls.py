from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CategoryViewSet,
    CommentDetailView,
    DashboardStatsView,
    TicketAttachmentListCreateView,
    TicketCommentListCreateView,
    TicketViewSet,
)

router = DefaultRouter()
router.register("tickets", TicketViewSet, basename="ticket")
router.register("categories", CategoryViewSet, basename="category")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "tickets/<int:ticket_pk>/comments/",
        TicketCommentListCreateView.as_view(),
        name="ticket-comments",
    ),
    path("comments/<int:pk>/", CommentDetailView.as_view(), name="comment-detail"),
    path(
        "tickets/<int:ticket_pk>/attachments/",
        TicketAttachmentListCreateView.as_view(),
        name="ticket-attachments",
    ),
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
]
