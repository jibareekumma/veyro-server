

from django.contrib.auth import get_user_model

from .models import Notification

STAFF_ROLES = ('support', 'operations', 'finance', 'super_admin')
SUPPORT_ROLES = ('support', 'super_admin')
OPERATIONS_ROLES = ('operations', 'support', 'super_admin')
ADMIN_ONLY = ('super_admin',)


def notify(user, kind, title, message, tracking_id='', ticket_id=''):
    return Notification.objects.create(
        user=user,
        kind=kind,
        title=title,
        message=message,
        tracking_id=tracking_id,
        ticket_id=ticket_id,
    )


def notify_staff(kind, title, message, tracking_id='', exclude_user=None, ticket_id='', roles=None):
    User = get_user_model()
    staff = (
        User.objects.filter(
            is_active=True,
            deleted_at__isnull=True,
            role__in=roles or STAFF_ROLES,
        )
        .exclude(password__startswith='!')
        .defer('avatar_data')
    )
    if exclude_user is not None:
        staff = staff.exclude(pk=exclude_user.pk)
    Notification.objects.bulk_create([
        Notification(
            user=member,
            kind=kind,
            title=title[:150],
            message=message[:255],
            tracking_id=tracking_id,
            ticket_id=ticket_id,
        )
        for member in staff
    ])