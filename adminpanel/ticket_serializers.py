

from rest_framework import serializers

from support.models import Ticket, TicketReply

from .serializers import initials_for

STATUS_KEYS = [key for key, label in Ticket.STATUS_CHOICES]


class AdminTicketListSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    customer_id = serializers.IntegerField(source='user_id', read_only=True)
    customer_name = serializers.CharField(source='user.full_name', read_only=True)
    customer_email = serializers.CharField(source='user.email', read_only=True)
    reply_count = serializers.IntegerField(read_only=True)
    has_response = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = (
            'id',
            'ticket_id',
            'subject',
            'category',
            'category_label',
            'tracking_id',
            'status',
            'status_label',
            'customer_id',
            'customer_name',
            'customer_email',
            'reply_count',
            'has_response',
            'created_at',
            'updated_at',
        )

    def get_has_response(self, obj):
        return getattr(obj, 'staff_reply_count', 0) > 0


class AdminReplySerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = TicketReply
        fields = ('id', 'message', 'is_staff_reply', 'author_name', 'created_at')

    def get_author_name(self, obj):
        if obj.author:
            return obj.author.full_name
        return 'Support Team' if obj.is_staff_reply else 'Customer'


class AdminTicketDetailSerializer(AdminTicketListSerializer):
    description = serializers.CharField(read_only=True)
    customer = serializers.SerializerMethodField()
    replies = AdminReplySerializer(many=True, read_only=True)

    class Meta(AdminTicketListSerializer.Meta):
        fields = AdminTicketListSerializer.Meta.fields + ('description', 'customer', 'replies')

    def get_customer(self, obj):
        user = obj.user
        return {
            'id': user.id,
            'full_name': user.full_name,
            'email': user.email,
            'phone': user.phone,
            'initials': initials_for(user.full_name),
        }


class AdminReplyInputSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000)

    def validate_message(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Write a reply before sending.')
        return value
   

class AdminStatusInputSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=STATUS_KEYS)