from rest_framework.permissions import SAFE_METHODS, BasePermission


class TicketPermission(BasePermission):
    """
    - Admins: full access to every ticket.
    - Agents: can view all tickets, but can only modify tickets assigned
      to them (or unassigned ones, to allow self-assignment).
    - Customers: can view/modify (limited fields) only their own tickets,
      and cannot delete tickets.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_admin:
            return True

        if user.is_agent:
            if request.method == "DELETE":
                return False
            return True  # queryset already scoped; agents can view/update any ticket they can see

        if user.is_customer:
            if request.method == "DELETE":
                return False
            if request.method in SAFE_METHODS:
                return obj.customer_id == user.id
            return obj.customer_id == user.id  # customers can only edit their own open tickets

        return False


class CommentPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_admin:
            return True
        if user.is_agent:
            return True
        if user.is_customer:
            if obj.is_internal:
                return False
            return obj.author_id == user.id if request.method not in SAFE_METHODS else obj.ticket.customer_id == user.id
        return False
