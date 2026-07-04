from django.contrib import admin

from .models import Attachment, Category, Comment, Ticket, TicketHistory


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


class TicketHistoryInline(admin.TabularInline):
    model = TicketHistory
    extra = 0
    readonly_fields = ("field_changed", "old_value", "new_value", "changed_by", "changed_at")
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number",
        "title",
        "status",
        "priority",
        "customer",
        "assigned_agent",
        "created_at",
    )
    list_filter = ("status", "priority", "category")
    search_fields = ("ticket_number", "title", "description")
    inlines = [CommentInline, AttachmentInline, TicketHistoryInline]
    readonly_fields = ("ticket_number", "created_at", "updated_at", "resolved_at", "closed_at")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("ticket", "author", "is_internal", "created_at")
    list_filter = ("is_internal",)
