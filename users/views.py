from rest_framework import generics, permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .permissions import IsAdmin
from .serializers import (
    AdminCreateUserSerializer,
    MyTokenObtainPairSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """POST /api/v1/auth/register/ — public self-registration as a customer."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MyTokenObtainPairView(TokenObtainPairView):
    """POST /api/v1/auth/login/ — obtain JWT access + refresh tokens."""

    serializer_class = MyTokenObtainPairSerializer


class MeView(APIView):
    """GET /api/v1/auth/me/ — current authenticated user's profile."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AdminUserViewSet(viewsets.ModelViewSet):
    """
    /api/v1/auth/users/ — Admin-only management of all user accounts
    (create agents/admins, deactivate accounts, list users, etc).
    """

    queryset = User.objects.all().order_by("-date_joined")
    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        if self.action == "create":
            return AdminCreateUserSerializer
        return UserSerializer

    filterset_fields = ["role", "is_active", "is_active_agent"]
    search_fields = ["username", "email", "first_name", "last_name"]
