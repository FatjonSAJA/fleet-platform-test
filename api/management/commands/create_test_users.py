from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = "Create 100 dummy users for pagination testing"

    def handle(self, *args, **kwargs):
        users = []
        for i in range(1, 101):
            username = f"testuser{i}"
            email = f"testuser{i}@example.com"
            if not User.objects.filter(username=username).exists():
                user = User(username=username, email=email)
                user.set_password("password123")
                users.append(user)

        User.objects.bulk_create(users)
        self.stdout.write(self.style.SUCCESS(f"✅ Created {len(users)} test users"))
