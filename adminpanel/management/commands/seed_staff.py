

import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

User = get_user_model()

DEMO_DOMAIN = '@veyro-demo.test'

DEMO_STAFF = [
    ('Amara Okafor', 'amara.okafor', 'support', 'active'),
    ('Daniel Mensah', 'daniel.mensah', 'operations', 'active'),
    ('Chiamaka Eze', 'chiamaka.eze', 'finance', 'active'),
    ('Ibrahim Sani', 'ibrahim.sani', 'operations', 'active'),
    ('Tunde Bakare', 'tunde.bakare', 'support', 'invited'),
    ('Grace Adeyemi', 'grace.adeyemi', 'finance', 'suspended'),
]


class Command(BaseCommand):
    help = 'Create or remove dummy staff accounts for the admin staff page.'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Remove all dummy staff.')

    def handle(self, *args, **options):
        if options['clear']:
            removed, _ = User.objects.filter(email__iendswith=DEMO_DOMAIN).delete()
            self.stdout.write(self.style.SUCCESS(f'Removed {removed} record(s).'))
            return

        created = 0
        for index, (name, handle, role, state) in enumerate(DEMO_STAFF):
            email = f'{handle}{DEMO_DOMAIN}'
            if User.objects.filter(email__iexact=email).exists():
                continue
            password = None if state == 'invited' else secrets.token_urlsafe(24)
            user = User.objects.create_user(
                email=email,
                password=password,
                full_name=name,
                role=role,
            )
            if state != 'invited':
                user.last_login = timezone.now() - timedelta(days=index, hours=index * 3)
            if state == 'suspended':
                user.is_active = False
            user.save()
            created += 1
        self.stdout.write(self.style.SUCCESS(f'Created {created} dummy staff account(s).'))