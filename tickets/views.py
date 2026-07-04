from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import TicketFilter
from .models import Attachment, Category, Comment, Ticket, TicketHistory
from .permissions import CommentPermission, TicketPermission
from .serializers import (
    AttachmentSerializer,
    CategorySerializer,
    CommentSerializer,
    TicketCreateSerializer,
    TicketDetailSerializer,
    TicketListSerializer,
    TicketUpdateSerializer,
)

TRACKED_FIELDS = ["status", "priority", "assigned_agent"]


class CategoryViewSet(viewsets.ModelViewSet):
    """
    /api/v1/categories/ — CRUD for ticket categories.
    Read access for everyone authenticated; write access restricted to
    Admins in get_permissions.
    """

    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        from users.permissions import IsAdmin
        from rest_framework.permissions import IsAuthenticated

        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAdmin()]
        return [IsAuthenticated()]


class TicketViewSet(viewsets.ModelViewSet):
    """
    /api/v1/tickets/ — core ticket CRUD, scoped by role:
      - Admin: sees all tickets.
      - Agent: sees tickets assigned to them + unassigned tickets.
      - Customer: sees only their own tickets.
    """

    permission_classes = [TicketPermission]
    filterset_class = TicketFilter
    search_fields = ["title", "description", "ticket_number"]
    ordering_fields = ["created_at", "updated_at", "priority", "status"]

    def get_queryset(self):
        user = self.request.user
        qs = Ticket.objects.select_related("customer", "assigned_agent", "category")

        if user.is_admin:
            return qs
        if user.is_agent:
            from django.db.models import Q

            return qs.filter(Q(assigned_agent=user) | Q(assigned_agent__isnull=True))
        return qs.filter(customer=user)

    def get_serializer_class(self):
        if self.action == "list":
            return TicketListSerializer
        if self.action == "create":
            return TicketCreateSerializer
        if self.action in ("update", "partial_update"):
            # Customers may only edit title/description of their own open ticket;
            # Agents/Admins update status/priority/assignment.
            if self.request.user.is_customer:
                return TicketCreateSerializer
            return TicketUpdateSerializer
        return TicketDetailSerializer

    def perform_update(self, serializer):
        instance = serializer.instance
        before = {field: getattr(instance, field) for field in TRACKED_FIELDS}
        updated = serializer.save()

        history_entries = []
        for field in TRACKED_FIELDS:
            old_value = str(before[field]) if before[field] is not None else ""
            new_value = str(getattr(updated, field)) if getattr(updated, field) is not None else ""
            if old_value != new_value:
                history_entries.append(
                    TicketHistory(
                        ticket=updated,
                        changed_by=self.request.user,
                        field_changed=field,
                        old_value=old_value,
                        new_value=new_value,
                    )
                )
        if history_entries:
            TicketHistory.objects.bulk_create(history_entries)

    def destroy(self, request, *args, **kwargs):
        if not request.user.is_admin:
            raise PermissionDenied("Only admins can delete tickets.")
        return super().destroy(request, *args, **kwargs)


class TicketCommentListCreateView(generics.ListCreateAPIView):
    """
    /api/v1/tickets/{ticket_id}/comments/ — list & add comments/replies
    on a specific ticket.
    """

    serializer_class = CommentSerializer

    def get_ticket(self):
        return Ticket.objects.get(pk=self.kwargs["ticket_pk"])

    def get_queryset(self):
        ticket = self.get_ticket()
        qs = ticket.comments.select_related("author")
        if self.request.user.is_customer:
            qs = qs.filter(is_internal=False)
        return qs

    def perform_create(self, serializer):
        ticket = self.get_ticket()
        serializer.save(ticket=ticket, author=self.request.user)


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Comment.objects.select_related("author", "ticket")
    serializer_class = CommentSerializer
    permission_classes = [CommentPermission]


class TicketAttachmentListCreateView(generics.ListCreateAPIView):
    """/api/v1/tickets/{ticket_id}/attachments/ — upload/list file attachments."""

    serializer_class = AttachmentSerializer

    def get_queryset(self):
        return Attachment.objects.filter(ticket_id=self.kwargs["ticket_pk"])

    def perform_create(self, serializer):
        serializer.save(ticket_id=self.kwargs["ticket_pk"], uploaded_by=self.request.user)


class DashboardStatsView(APIView):
    """
    GET /api/v1/dashboard/stats/ — quick counts for a support dashboard,
    scoped to the same visibility rules as the ticket list.
    """

    def get(self, request):
        user = request.user
        qs = Ticket.objects.all()
        if user.is_agent:
            from django.db.models import Q

            qs = qs.filter(Q(assigned_agent=user) | Q(assigned_agent__isnull=True))
        elif user.is_customer:
            qs = qs.filter(customer=user)

        data = {
            "total": qs.count(),
            "by_status": {
                choice: qs.filter(status=choice).count() for choice, _ in Ticket.Status.choices
            },
            "by_priority": {
                choice: qs.filter(priority=choice).count() for choice, _ in Ticket.Priority.choices
            },
            "unassigned": qs.filter(assigned_agent__isnull=True).count(),
            "generated_at": timezone.now(),
        }
        return Response(data, status=status.HTTP_200_OK)
