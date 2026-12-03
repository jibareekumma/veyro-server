

from django.urls import path

from pricing.views import PricingSettingsView

from .views import (
    AcceptInviteView,
    CustomerDetailView,
    CustomerListView,
    CustomerNotifyView,
    CustomerShipmentsView,
    CustomerStateView,
    CustomerStatsView,
    OverviewView,
    StaffView,
)

urlpatterns = [
    path('overview/', OverviewView.as_view()),
    path('staff/', StaffView.as_view()),
    path('accept-invite/', AcceptInviteView.as_view()),
    path('pricing/', PricingSettingsView.as_view()),
    path('customers/', CustomerListView.as_view()),
    path('customers/stats/', CustomerStatsView.as_view()),
    path('customers/<int:pk>/', CustomerDetailView.as_view()),
    path('customers/<int:pk>/shipments/', CustomerShipmentsView.as_view()),
    path('customers/<int:pk>/suspend/', CustomerStateView.as_view(make_active=False)),
    path('customers/<int:pk>/activate/', CustomerStateView.as_view(make_active=True)),
    path('customers/<int:pk>/notify/', CustomerNotifyView.as_view()),
]