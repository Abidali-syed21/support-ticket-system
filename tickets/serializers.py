from django.utils import timezone
from rest_framework import serializers

from users.models import User
from users.serializers import UserSerializer

from .models import Attachment, Category, Comment, Ticket, TicketHistory


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "description", "created_at")


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "ticket", "author", "message", "is_internal", "created_at")
        read_only_fields = ("id", "ticket", "author", "created_at")

    def validate(self, attrs):
        request = self.context["request"]
        # Customers can never post/see internal notes.
        if request.user.is_customer and attrs.get("is_internal"):
            raise serializers.ValidationError(
                {"is_internal": "Customers cannot create internal notes."}
            )
        return attrs


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)

    class Meta:
        model = Attachment
        fields = ("id", "ticket", "file", "uploaded_by", "uploaded_at")
        read_only_fields = ("id", "ticket", "uploaded_by", "uploaded_at")


class TicketHistorySerializer(serializers.ModelSerializer):
    changed_by = UserSerializer(read_only=True)

    class Meta:
        model = TicketHistory
        fields = ("id", "field_changed", "old_value", "new_value", "changed_by", "changed_at")


class TicketListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""

    customer = UserSerializer(read_only=True)
    assigned_agent = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id",
            "ticket_number",
            "title",
            "category",
            "status",
            "priority",
            "customer",
            "assigned_agent",
            "created_at",
            "updated_at",
        )


class TicketDetailSerializer(serializers.ModelSerializer):
    """Full serializer including nested comments, attachments and history."""

    customer = UserSerializer(read_only=True)
    assigned_agent = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        source="category", queryset=Category.objects.all(), write_only=True, required=False
    )
    comments = serializers.SerializerMethodField()
    attachments = AttachmentSerializer(many=True, read_only=True)
    history = TicketHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id",
            "ticket_number",
            "title",
            "description",
            "category",
            "category_id",
            "status",
            "priority",
            "customer",
            "assigned_agent",
            "comments",
            "attachments",
            "history",
            "created_at",
            "updated_at",
            "resolved_at",
            "closed_at",
        )
        read_only_fields = (
            "id",
            "ticket_number",
            "customer",
            "assigned_agent",
            "comments",
            "attachments",
            "history",
            "created_at",
            "updated_at",
            "resolved_at",
            "closed_at",
        )

    def get_comments(self, obj):
        request = self.context["request"]
        qs = obj.comments.all()
        if request.user.is_customer:
            qs = qs.filter(is_internal=False)
        return CommentSerializer(qs, many=True, context=self.context).data


class TicketCreateSerializer(serializers.ModelSerializer):
    """Used by Customers to create a new ticket."""

    class Meta:
        model = Ticket
        fields = ("id", "title", "description", "category", "priority")

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["customer"] = request.user
        return super().create(validated_data)


class TicketUpdateSerializer(serializers.ModelSerializer):
    """
    Used by Agents/Admins to update status, priority and assignment.
    Automatically stamps resolved_at/closed_at and writes a TicketHistory
    entry (handled in the view) whenever status/priority/assignee changes.
    """

    assigned_agent = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.AGENT), required=False, allow_null=True
    )

    class Meta:
        model = Ticket
        fields = ("status", "priority", "assigned_agent", "category")

    def update(self, instance, validated_data):
        if validated_data.get("status") == Ticket.Status.RESOLVED and instance.status != Ticket.Status.RESOLVED:
            instance.resolved_at = timezone.now()
        if validated_data.get("status") == Ticket.Status.CLOSED and instance.status != Ticket.Status.CLOSED:
            instance.closed_at = timezone.now()
        return super().update(instance, validated_data)
