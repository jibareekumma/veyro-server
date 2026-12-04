

from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification
        fields = (
            'id',
            'kind',
            'title',
            'message',
            'tracking_id',
            'ticket_id',
            'is_read',
            'created_at',
        )