

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from shipments.models import Shipment

User = get_user_model()

INVITABLE_ROLES = ('support', 'operations', 'finance', 'super_admin')

ACTIVE_WINDOW_DAYS = 90


def activity_cutoff():
    return timezone.now() - timedelta(days=ACTIVE_WINDOW_DAYS)


def initials_for(name):
    parts = [part for part in (name or '').split() if part]
    if not parts:
        return '?'
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


class StaffSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    initials = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'full_name',
            'phone',
            'role',
            'is_active',
            'date_joined',
            'last_login',
            'status',
            'initials',
            'avatar',
        )

    def get_status(self, obj):
        if not obj.is_active:
            return 'disabled'
        if not obj.has_usable_password():
            return 'invited'
        return 'active'

    def get_initials(self, obj):
        return initials_for(obj.full_name)

    def get_avatar(self, obj):
        request = self.context.get('request')
        if request is None or not obj.avatar_updated:
            return None
        version = int(obj.avatar_updated.timestamp())
        return request.build_absolute_uri(f'/api/auth/avatar/{obj.id}/') + f'?v={version}'


class InviteStaffSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=INVITABLE_ROLES)

    def validate_email(self, value):
        return value.lower()


class UpdateStaffSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False)
    role = serializers.ChoiceField(choices=INVITABLE_ROLES, required=False)


class AcceptInviteSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField()
    confirm_password = serializers.CharField()

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        try:
            validate_password(attrs['password'])
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': list(error.messages)})
        return attrs


class CustomerShipmentSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    origin_city = serializers.CharField(source='sender_city', read_only=True)
    destination_city = serializers.CharField(source='receiver_city', read_only=True)

    class Meta:
        model = Shipment
        fields = (
            'tracking_id',
            'status',
            'status_label',
            'description',
            'origin_city',
            'destination_city',
            'created_at',
            'updated_at',
        )


class CustomerListSerializer(serializers.ModelSerializer):
    initials = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    shipments = serializers.IntegerField(source='shipment_count', read_only=True)
    last_shipment = serializers.DateTimeField(source='last_shipment_at', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'full_name',
            'initials',
            'email',
            'phone',
            'country',
            'status',
            'date_joined',
            'avatar',
            'shipments',
            'last_shipment',
        )

    def get_initials(self, obj):
        return initials_for(obj.full_name)

    def get_status(self, obj):
        if not obj.is_active:
            return 'suspended'
        cutoff = activity_cutoff()
        if obj.date_joined >= cutoff:
            return 'active'
        if obj.last_shipment_at and obj.last_shipment_at >= cutoff:
            return 'active'
        return 'inactive'

    def get_avatar(self, obj):
        request = self.context.get('request')
        if request is None or not obj.avatar_updated:
            return None
        version = int(obj.avatar_updated.timestamp())
        return request.build_absolute_uri(f'/api/auth/avatar/{obj.id}/') + f'?v={version}'


class CustomerDetailSerializer(CustomerListSerializer):
    recent_shipments = serializers.SerializerMethodField()
    addresses = serializers.SerializerMethodField()
    activity = serializers.SerializerMethodField()

    class Meta(CustomerListSerializer.Meta):
        fields = CustomerListSerializer.Meta.fields + ('recent_shipments', 'addresses', 'activity')

    def get_recent_shipments(self, obj):
        shipments = obj.shipments.order_by('-created_at')[:5]
        return CustomerShipmentSerializer(shipments, many=True).data

    def get_addresses(self, obj):
        return [
            {
                'id': address.id,
                'category': address.get_category_display(),
                'address_line': address.address_line,
                'city': address.city,
                'state_province': address.state_province,
                'postal_code': address.postal_code,
                'country': address.country,
                'is_default': address.is_default,
            }
            for address in obj.saved_addresses.all()
        ]

    def get_activity(self, obj):
        items = [{'label': 'Account created', 'date': obj.date_joined}]
        for shipment in obj.shipments.order_by('-created_at')[:5]:
            items.append({
                'label': f'Shipment {shipment.tracking_id} created',
                'date': shipment.created_at,
            })
        items.sort(key=lambda item: item['date'], reverse=True)
        return items


class NotifyCustomerSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=150)
    message = serializers.CharField(max_length=255)