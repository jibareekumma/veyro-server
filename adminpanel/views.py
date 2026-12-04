

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import signing
from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import UserSerializer
from accounts.views import build_tokens
from notifications.models import Notification
from notifications.services import ADMIN_ONLY, notify_staff
from shipments.models import Shipment

from .permissions import CanManageCustomers, IsStaffMember, IsSuperAdmin
from .serializers import (
    AcceptInviteSerializer,
    CustomerDetailSerializer,
    CustomerListSerializer,
    CustomerShipmentSerializer,
    InviteStaffSerializer,
    NotifyCustomerSerializer,
    StaffSerializer,
    UpdateStaffSerializer,
    activity_cutoff,
)

User = get_user_model()

INVITE_SALT = 'veyro-staff-invite'
INVITE_MAX_AGE = 60 * 60 * 24 * 7

CUSTOMER_PAGE_SIZE = 10


def alert_admins(kind, title, message, actor=None):
    notify_staff(kind, title, message, exclude_user=actor, roles=ADMIN_ONLY)


def customer_queryset():
    cutoff = activity_cutoff()
    own = Shipment.objects.filter(user=OuterRef('pk'))
    count_subquery = own.order_by().values('user').annotate(total=Count('id')).values('total')
    return (
        User.objects.filter(role=User.CUSTOMER, deleted_at__isnull=True)
        .defer('avatar_data')
        .annotate(
            shipment_count=Coalesce(Subquery(count_subquery), Value(0)),
            last_shipment_at=Subquery(own.order_by('-created_at').values('created_at')[:1]),
            has_recent_shipment=Exists(own.filter(created_at__gte=cutoff)),
        )
    )


def get_customer(pk):
    return get_object_or_404(customer_queryset(), pk=pk)


def staff_queryset():
    return (
        User.objects.exclude(role=User.CUSTOMER)
        .filter(deleted_at__isnull=True)
        .defer('avatar_data')
    )


def get_staff_member(pk):
    return get_object_or_404(staff_queryset(), pk=pk)


def block_self(request, member):
    if member.pk == request.user.pk:
        return Response(
            {'detail': 'You cannot change your own account.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def make_invite_token(user):
    return signing.dumps({'uid': user.id}, salt=INVITE_SALT)


class OverviewView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        week_ago = timezone.now() - timedelta(days=7)
        customers = User.objects.filter(role=User.CUSTOMER, deleted_at__isnull=True)
        staff = staff_queryset()
        return Response({
            'total_customers': customers.count(),
            'new_customers_7d': customers.filter(date_joined__gte=week_ago).count(),
            'total_staff': staff.count(),
            'active_staff': staff.filter(is_active=True).count(),
        })


class StaffView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        staff = staff_queryset().order_by('-date_joined')
        return Response(StaffSerializer(staff, many=True, context={'request': request}).data)

    def post(self, request):
        serializer = InviteStaffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.filter(email__iexact=data['email']).first()
        if user is None:
            user = User.objects.create_user(
                email=data['email'],
                password=None,
                full_name=data['full_name'],
                role=data['role'],
            )
        elif user.is_staff_member and not user.has_usable_password() and user.deleted_at is None:
            user.full_name = data['full_name']
            user.role = data['role']
            user.save(update_fields=['full_name', 'role'])
        else:
            return Response(
                {'email': 'An account with this email already exists.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        alert_admins(
            'staff',
            'Staff invited',
            f'{request.user.full_name} invited {user.full_name} as {user.get_role_display()}.',
            request.user,
        )
        return Response(
            {'user': StaffSerializer(user, context={'request': request}).data, 'invite_token': make_invite_token(user)},
            status=status.HTTP_201_CREATED,
        )


class StaffMemberView(APIView):
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):
        member = get_staff_member(pk)
        blocked = block_self(request, member)
        if blocked:
            return blocked
        serializer = UpdateStaffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changes = serializer.validated_data
        role_changed = 'role' in changes and changes['role'] != member.role
        for field, value in changes.items():
            setattr(member, field, value)
        if changes:
            member.save(update_fields=list(changes.keys()))
        if role_changed:
            alert_admins(
                'staff',
                'Staff role changed',
                f'{request.user.full_name} changed {member.full_name} to {member.get_role_display()}.',
                request.user,
            )
        return Response(StaffSerializer(member, context={'request': request}).data)

    def delete(self, request, pk):
        member = get_staff_member(pk)
        blocked = block_self(request, member)
        if blocked:
            return blocked
        name = member.full_name
        if not member.has_usable_password():
            member.delete()
        else:
            member.is_active = False
            member.deleted_at = timezone.now()
            member.avatar_data = None
            member.avatar_type = ''
            member.avatar_updated = None
            member.save(update_fields=[
                'is_active',
                'deleted_at',
                'avatar_data',
                'avatar_type',
                'avatar_updated',
            ])
        alert_admins(
            'staff',
            'Staff removed',
            f'{request.user.full_name} removed {name} from the staff list.',
            request.user,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class StaffStateView(APIView):
    permission_classes = [IsSuperAdmin]
    make_active = False

    def post(self, request, pk):
        member = get_staff_member(pk)
        blocked = block_self(request, member)
        if blocked:
            return blocked
        member.is_active = self.make_active
        member.save(update_fields=['is_active'])
        action = 'activated' if self.make_active else 'suspended'
        alert_admins(
            'staff',
            f'Staff {action}',
            f'{request.user.full_name} {action} the account of {member.full_name}.',
            request.user,
        )
        return Response(StaffSerializer(member, context={'request': request}).data)


class StaffReinviteView(APIView):
    permission_classes = [IsSuperAdmin]

    def post(self, request, pk):
        member = get_staff_member(pk)
        if not member.is_active or member.has_usable_password():
            return Response(
                {'detail': 'Only pending invites can be resent.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'invite_token': make_invite_token(member)})


class AcceptInviteView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = AcceptInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payload = signing.loads(
                serializer.validated_data['token'],
                salt=INVITE_SALT,
                max_age=INVITE_MAX_AGE,
            )
        except signing.BadSignature:
            return Response(
                {'detail': 'This invite link is invalid or has expired.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = User.objects.filter(id=payload.get('uid')).first()
        if user is None or not user.is_active or not user.is_staff_member or user.has_usable_password():
            return Response(
                {'detail': 'This invite link is no longer valid.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data['password'])
        user.save(update_fields=['password'])
        alert_admins(
            'staff',
            'Invite accepted',
            f'{user.full_name} accepted the invite and joined as {user.get_role_display()}.',
            user,
        )
        return Response({
            'user': UserSerializer(user, context={'request': request}).data,
            'tokens': build_tokens(user),
        })


class CustomerListView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        queryset = customer_queryset()
        cutoff = activity_cutoff()
        recent = Q(date_joined__gte=cutoff) | Q(has_recent_shipment=True)

        search = request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )

        status_key = request.query_params.get('status', '')
        if status_key == 'active':
            queryset = queryset.filter(is_active=True).filter(recent)
        elif status_key == 'inactive':
            queryset = queryset.filter(is_active=True).exclude(recent)
        elif status_key == 'suspended':
            queryset = queryset.filter(is_active=False)

        joined = request.query_params.get('joined', '')
        if joined in ('7', '30', '90'):
            queryset = queryset.filter(date_joined__gte=timezone.now() - timedelta(days=int(joined)))

        paginator = Paginator(queryset.order_by('-date_joined', '-id'), CUSTOMER_PAGE_SIZE)
        page = paginator.get_page(request.query_params.get('page'))
        return Response({
            'count': paginator.count,
            'page': page.number,
            'num_pages': paginator.num_pages,
            'page_size': CUSTOMER_PAGE_SIZE,
            'results': CustomerListSerializer(
                page.object_list,
                many=True,
                context={'request': request},
            ).data,
        })


class CustomerStatsView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        queryset = customer_queryset()
        live = queryset.filter(is_active=True)
        recent = Q(date_joined__gte=activity_cutoff()) | Q(has_recent_shipment=True)
        week_ago = timezone.now() - timedelta(days=7)
        return Response({
            'total': queryset.count(),
            'new_7d': queryset.filter(date_joined__gte=week_ago).count(),
            'active': live.filter(recent).count(),
            'inactive': live.exclude(recent).count(),
            'suspended': queryset.filter(is_active=False).count(),
        })


class CustomerDetailView(APIView):

    def get_permissions(self):
        if self.request.method == 'DELETE':
            return [IsSuperAdmin()]
        return [IsStaffMember()]

    def get(self, request, pk):
        customer = get_customer(pk)
        return Response(CustomerDetailSerializer(customer, context={'request': request}).data)

    def delete(self, request, pk):
        customer = get_customer(pk)
        name = customer.full_name
        customer.is_active = False
        customer.deleted_at = timezone.now()
        customer.avatar_data = None
        customer.avatar_type = ''
        customer.avatar_updated = None
        customer.save(update_fields=[
            'is_active',
            'deleted_at',
            'avatar_data',
            'avatar_type',
            'avatar_updated',
        ])
        alert_admins(
            'account',
            'Customer deleted',
            f'{request.user.full_name} deleted the customer {name}.',
            request.user,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomerShipmentsView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request, pk):
        customer = get_customer(pk)
        shipments = customer.shipments.order_by('-created_at')[:100]
        return Response(CustomerShipmentSerializer(shipments, many=True).data)


class CustomerStateView(APIView):
    permission_classes = [CanManageCustomers]
    make_active = False

    def post(self, request, pk):
        customer = get_customer(pk)
        customer.is_active = self.make_active
        customer.save(update_fields=['is_active'])
        action = 'activated' if self.make_active else 'suspended'
        alert_admins(
            'account',
            f'Customer {action}',
            f'{request.user.full_name} {action} the account of {customer.full_name}.',
            request.user,
        )
        return Response(CustomerDetailSerializer(customer, context={'request': request}).data)


class CustomerNotifyView(APIView):
    permission_classes = [CanManageCustomers]

    def post(self, request, pk):
        customer = get_customer(pk)
        serializer = NotifyCustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        Notification.objects.create(
            user=customer,
            kind='admin_alert',
            title=serializer.validated_data['title'],
            message=serializer.validated_data['message'],
        )
        return Response({'sent': True}, status=status.HTTP_201_CREATED)