

from rest_framework.response import Response
from rest_framework.views import APIView

from adminpanel.permissions import CanManagePricing, IsStaffMember

from .models import PricingSettings
from .serializers import PricingSettingsSerializer


class PricingSettingsView(APIView):
    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsStaffMember()]
        return [CanManagePricing()]

    def get(self, request):
        return Response(PricingSettingsSerializer(PricingSettings.load()).data)

    def patch(self, request):
        instance = PricingSettings.load()
        serializer = PricingSettingsSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        return Response(serializer.data)