

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.services import notify
from support.models import Ticket, TicketReply

from .permissions import CanManageTickets, IsStaffMember
from .ticket_serializers import (
    AdminReplyInputSerializer,
    AdminStatusInputSerializer,
    AdminTicketDetailSerializer,
    AdminTicketListSerializer,
)

TICKET_PAGE_SIZE = 10
STATUS_KEYS = [key for key, label in Ticket.STATUS_CHOICES]
CATEGORY_KEYS = [key for key, label in Ticket.CATEGORY_CHOICES]


def ticket_queryset():
    return Ticket.objects.select_related('user').annotate(
        reply_count=Count('replies', distinct=True),
        staff_reply_count=Count('replies', filter=Q(replies__is_staff_reply=True), distinct=True),
    )


def get_ticket(ticket_id):
    queryset = ticket_queryset().prefetch_related('replies__author')
    return get_object_or_404(queryset, ticket_id=ticket_id.strip().upper())


def detail_response(request, ticket_id):
    ticket = get_ticket(ticket_id)
    return Response(AdminTicketDetailSerializer(ticket, context={'request': request}).data)


class AdminTicketListView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        queryset = ticket_queryset()

        status_key = request.query_params.get('status', '')
        if status_key in STATUS_KEYS:
            queryset = queryset.filter(status=status_key)

        category_key = request.query_params.get('category', '')
        if category_key in CATEGORY_KEYS:
            queryset = queryset.filter(category=category_key)

        search = request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(ticket_id__icontains=search)
                | Q(subject__icontains=search)
                | Q(tracking_id__icontains=search)
                | Q(user__full_name__icontains=search)
                | Q(user__email__icontains=search)
            )

        paginator = Paginator(queryset.order_by('-updated_at', '-id'), TICKET_PAGE_SIZE)
        page = paginator.get_page(request.query_params.get('page'))
        return Response({
            'count': paginator.count,
            'page': page.number,
            'num_pages': paginator.num_pages,
            'page_size': TICKET_PAGE_SIZE,
            'results': AdminTicketListSerializer(
                page.object_list,
                many=True,
                context={'request': request},
            ).data,
        })


class AdminTicketStatsView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        counts = Ticket.objects.aggregate(
            total=Count('id'),
            open=Count('id', filter=Q(status='open')),
            in_progress=Count('id', filter=Q(status='in_progress')),
            resolved=Count('id', filter=Q(status='resolved')),
            closed=Count('id', filter=Q(status='closed')),
        )
        return Response(counts)


class AdminTicketDetailView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request, ticket_id):
        return detail_response(request, ticket_id)


class AdminTicketReplyView(APIView):
    permission_classes = [CanManageTickets]

    def post(self, request, ticket_id):
        ticket = get_ticket(ticket_id)
        if ticket.status == 'closed':
            return Response(
                {'detail': 'This ticket is closed. Reopen it to reply.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = AdminReplyInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        TicketReply.objects.create(
            ticket=ticket,
            author=request.user,
            is_staff_reply=True,
            message=serializer.validated_data['message'],
        )
        return detail_response(request, ticket.ticket_id)


class AdminTicketStatusView(APIView):
    permission_classes = [CanManageTickets]

    def post(self, request, ticket_id):
        ticket = get_ticket(ticket_id)
        serializer = AdminStatusInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data['status']
        if new_status != ticket.status:
            ticket.status = new_status
            ticket.save(update_fields=['status', 'updated_at'])
            if new_status in ('resolved', 'closed'):
                notify(
                    ticket.user,
                    'system',
                    f'Ticket {ticket.get_status_display().lower()}',
                    f'Your ticket {ticket.ticket_id} has been marked as {ticket.get_status_display().lower()}.',
                    ticket.tracking_id,
                )
        return detail_response(request, ticket.ticket_id)