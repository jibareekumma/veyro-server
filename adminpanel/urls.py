

from django.urls import path

from pricing.views import PricingSettingsView

from .views import AcceptInviteView, OverviewView, StaffView

urlpatterns = [
    path('overview/', OverviewView.as_view()),
    path('staff/', StaffView.as_view()),
    path('accept-invite/', AcceptInviteView.as_view()),
    path('pricing/', PricingSettingsView.as_view()),
]