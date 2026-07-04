from django.core.management.base import BaseCommand

from tickets.models import Category, Ticket
from users.models import User


class Command(BaseCommand):
    help = "Seed the database with demo users, categories and tickets."

    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "role": User.Role.ADMIN, "is_staff": True, "is_superuser": True},
        )
        admin.set_password("Admin@12345")
        admin.save()

        agent, _ = User.objects.get_or_create(
            username="agent_jane",
            defaults={"email": "jane@example.com", "role": User.Role.AGENT, "department": "Technical"},
        )
        agent.set_password("Agent@12345")
        agent.save()

        customer, _ = User.objects.get_or_create(
            username="customer_bob",
            defaults={"email": "bob@example.com", "role": User.Role.CUSTOMER},
        )
        customer.set_password("Customer@12345")
        customer.save()

        categories = {}
        for name in ["Billing", "Technical", "Account", "General"]:
            categories[name], _ = Category.objects.get_or_create(name=name)

        if not Ticket.objects.exists():
            Ticket.objects.create(
                title="Cannot log in to my account",
                description="I get an 'invalid credentials' error even though my password is correct.",
                category=categories["Account"],
                priority=Ticket.Priority.HIGH,
                customer=customer,
                assigned_agent=agent,
            )
            Ticket.objects.create(
                title="Invoice amount looks incorrect",
                description="My last invoice charged me twice for the same subscription.",
                category=categories["Billing"],
                priority=Ticket.Priority.MEDIUM,
                customer=customer,
            )

        self.stdout.write(self.style.SUCCESS("Seed data created."))
        self.stdout.write("Admin login:    admin / Admin@12345")
        self.stdout.write("Agent login:    agent_jane / Agent@12345")
        self.stdout.write("Customer login: customer_bob / Customer@12345")
