from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User

from .models import Category, Ticket


class TicketWorkflowTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin1", password="Pass@12345", role=User.Role.ADMIN
        )
        self.agent = User.objects.create_user(
            username="agent1", password="Pass@12345", role=User.Role.AGENT
        )
        self.customer = User.objects.create_user(
            username="cust1", password="Pass@12345", role=User.Role.CUSTOMER
        )
        self.category = Category.objects.create(name="Technical")

    def auth(self, user):
        url = reverse("token_obtain_pair")
        resp = self.client.post(url, {"username": user.username, "password": "Pass@12345"})
        token = resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_customer_can_create_ticket(self):
        self.auth(self.customer)
        url = reverse("ticket-list")
        payload = {
            "title": "App crashes on startup",
            "description": "The mobile app crashes every time I open it.",
            "category": self.category.id,
            "priority": "high",
        }
        resp = self.client.post(url, payload)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Ticket.objects.count(), 1)
        self.assertEqual(Ticket.objects.first().customer, self.customer)

    def test_customer_cannot_see_others_tickets(self):
        other_customer = User.objects.create_user(
            username="cust2", password="Pass@12345", role=User.Role.CUSTOMER
        )
        Ticket.objects.create(
            title="Other's ticket", description="desc", customer=other_customer
        )
        self.auth(self.customer)
        url = reverse("ticket-list")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 0)

    def test_agent_can_assign_self_and_update_status(self):
        ticket = Ticket.objects.create(
            title="Password reset issue", description="desc", customer=self.customer
        )
        self.auth(self.agent)
        url = reverse("ticket-detail", args=[ticket.id])
        resp = self.client.patch(url, {"status": "in_progress", "assigned_agent": self.agent.id})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, "in_progress")
        self.assertEqual(ticket.assigned_agent, self.agent)
        self.assertEqual(ticket.history.count(), 2)  # status + assigned_agent changed

    def test_customer_cannot_delete_ticket(self):
        ticket = Ticket.objects.create(
            title="Test", description="desc", customer=self.customer
        )
        self.auth(self.customer)
        url = reverse("ticket-detail", args=[ticket.id])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_internal_comment_hidden_from_customer(self):
        ticket = Ticket.objects.create(
            title="Test", description="desc", customer=self.customer, assigned_agent=self.agent
        )
        self.auth(self.agent)
        comment_url = reverse("ticket-comments", args=[ticket.id])
        self.client.post(comment_url, {"message": "internal note", "is_internal": True})

        self.auth(self.customer)
        resp = self.client.get(comment_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 0)
