

from decimal import Decimal

from django.conf import settings
from django.db import models


class PricingSettings(models.Model):
    price_standard = models.PositiveIntegerField(default=1250)
    price_express = models.PositiveIntegerField(default=1890)
    price_priority = models.PositiveIntegerField(default=3200)

    per_kg_standard = models.PositiveIntegerField(default=150)
    per_kg_express = models.PositiveIntegerField(default=250)
    per_kg_priority = models.PositiveIntegerField(default=400)

    mode_ocean = models.PositiveIntegerField(default=100)
    mode_road = models.PositiveIntegerField(default=115)
    mode_air = models.PositiveIntegerField(default=160)

    method_fcl = models.PositiveIntegerField(default=100)
    method_lcl = models.PositiveIntegerField(default=110)

    fuel_percent = models.PositiveIntegerField(default=16)
    insurance_cents = models.PositiveIntegerField(default=50)
    included_kg = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('1'))

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'pricing settings'

    @classmethod
    def load(cls):
        instance, _ = cls.objects.get_or_create(pk=1)
        return instance

    def delivery_price(self, method):
        return getattr(self, f'price_{method}')

    def per_kg_cents(self, method):
        return getattr(self, f'per_kg_{method}')

    def mode_percent(self, mode):
        if not mode:
            return 100
        return getattr(self, f'mode_{mode}', 100)

    def method_percent(self, method):
        if not method:
            return 100
        return getattr(self, f'method_{method}', 100)

    def __str__(self):
        return 'Pricing settings'