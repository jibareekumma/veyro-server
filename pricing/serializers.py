

from decimal import Decimal

from rest_framework import serializers

from .models import PricingSettings

PRICE_FIELDS = ['price_standard', 'price_express', 'price_priority']
RATE_FIELDS = ['per_kg_standard', 'per_kg_express', 'per_kg_priority']
MODE_FIELDS = ['mode_ocean', 'mode_road', 'mode_air']
METHOD_FIELDS = ['method_fcl', 'method_lcl']

EXTRA_KWARGS = {
    **{name: {'min_value': 100, 'max_value': 10000000} for name in PRICE_FIELDS},
    **{name: {'min_value': 0, 'max_value': 1000000} for name in RATE_FIELDS},
    **{name: {'min_value': 50, 'max_value': 500} for name in MODE_FIELDS + METHOD_FIELDS},
    'fuel_percent': {'min_value': 0, 'max_value': 50},
    'insurance_cents': {'min_value': 0, 'max_value': 100000},
    'included_kg': {'min_value': Decimal('0'), 'max_value': Decimal('1000')},
}


class PricingSettingsSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PricingSettings
        fields = (
            PRICE_FIELDS
            + RATE_FIELDS
            + MODE_FIELDS
            + METHOD_FIELDS
            + ['fuel_percent', 'insurance_cents', 'included_kg', 'updated_at', 'updated_by_name']
        )
        read_only_fields = ['updated_at']
        extra_kwargs = EXTRA_KWARGS

    def get_updated_by_name(self, obj):
        user = obj.updated_by
        if not user:
            return ''
        return getattr(user, 'full_name', '') or getattr(user, 'email', '')

    def validate(self, attrs):
        def value(name):
            return attrs.get(name, getattr(self.instance, name))

        prices = [value(name) for name in PRICE_FIELDS]
        modes = [value(name) for name in MODE_FIELDS]
        methods = [value(name) for name in METHOD_FIELDS]

        lowest = (min(prices) * min(modes) * min(methods) + 5000) // 10000
        fuel = (lowest * value('fuel_percent') + 50) // 100

        if lowest - fuel < value('insurance_cents'):
            raise serializers.ValidationError({
                'insurance_cents': 'Insurance and fuel surcharge are too high for the lowest price.'
            })

        return attrs