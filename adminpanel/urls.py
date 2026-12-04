

from django.urls import path

from pricing.views import PricingSettingsView

from .ticket_views import (
    AdminTicketDetailView,
    AdminTicketListView,
    AdminTicketReplyView,
    AdminTicketStatsView,
    AdminTicketStatusView,
)
from .views import (
    AcceptInviteView,
    CustomerDetailView,
    CustomerListView,
    CustomerNotifyView,
    CustomerShipmentsView,
    CustomerStateView,
    CustomerStatsView,
    OverviewView,
    StaffMemberView,
    StaffReinviteView,
    StaffStateView,
    StaffView,
)

urlpatterns = [
    path('overview/', OverviewView.as_view()),
    path('staff/', StaffView.as_view()),
    path('staff/<int:pk>/', StaffMemberView.as_view()),
    path('staff/<int:pk>/suspend/', StaffStateView.as_view(make_active=False)),
    path('staff/<int:pk>/activate/', StaffStateView.as_view(make_active=True)),
    path('staff/<int:pk>/invite/', StaffReinviteView.as_view()),
    path('accept-invite/', AcceptInviteView.as_view()),
    path('pricing/', PricingSettingsView.as_view()),
    path('customers/', CustomerListView.as_view()),
    path('customers/stats/', CustomerStatsView.as_view()),
    path('customers/<int:pk>/', CustomerDetailView.as_view()),
    path('customers/<int:pk>/shipments/', CustomerShipmentsView.as_view()),
    path('customers/<int:pk>/suspend/', CustomerStateView.as_view(make_active=False)),
    path('customers/<int:pk>/activate/', CustomerStateView.as_view(make_active=True)),
    path('customers/<int:pk>/notify/', CustomerNotifyView.as_view()),
    path('tickets/', AdminTicketListView.as_view()),
    path('tickets/stats/', AdminTicketStatsView.as_view()),
    path('tickets/<str:ticket_id>/', AdminTicketDetailView.as_view()),
    path('tickets/<str:ticket_id>/reply/', AdminTicketReplyView.as_view()),
    path('tickets/<str:ticket_id>/status/', AdminTicketStatusView.as_view()),
]