import django_filters

from .models import Ticket


class TicketFilter(django_filters.FilterSet):
    status = django_filters.CharFilter(field_name="status")
    priority = django_filters.CharFilter(field_name="priority")
    category = django_filters.NumberFilter(field_name="category_id")
    assigned_agent = django_filters.NumberFilter(field_name="assigned_agent_id")
    customer = django_filters.NumberFilter(field_name="customer_id")
    created_after = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_before = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="lte")
    unassigned = django_filters.BooleanFilter(
        field_name="assigned_agent", lookup_expr="isnull"
    )

    class Meta:
        model = Ticket
        fields = [
            "status",
            "priority",
            "category",
            "assigned_agent",
            "customer",
            "created_after",
            "created_before",
            "unassigned",
        ]
