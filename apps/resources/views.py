from django.db import models, transaction
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import (
    ResourcePool, ResourceType, Resource, ReservationRule,
    ResourceReservation, ResourceUsageLog
)
from .serializers import (
    ResourcePoolSerializer, ResourceTypeSerializer,
    ResourceListSerializer, ResourceDetailSerializer, ResourceCreateSerializer,
    ReservationRuleSerializer, ReservationRuleCreateSerializer,
    ResourceReservationListSerializer, ResourceReservationDetailSerializer, ResourceReservationCreateSerializer,
    ResourceUsageLogSerializer,
    ResourceAvailabilitySerializer, ScanQRSerializer
)


class ResourcePoolViewSet(viewsets.ModelViewSet):
    queryset = ResourcePool.objects.filter(is_deleted=False)
    serializer_class = ResourcePoolSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get('status')
        department = self.request.query_params.get('department')
        
        if status:
            queryset = queryset.filter(status=status)
        if department:
            queryset = queryset.filter(department__icontains=department)
        
        return queryset.order_by('code')
    
    @action(detail=True, methods=['get'], url_path='resources')
    def get_resources(self, request, pk=None):
        pool = self.get_object()
        resources = pool.resources.filter(is_deleted=False)
        
        serializer = ResourceListSerializer(resources, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'], url_path='rules')
    def get_rules(self, request, pk=None):
        pool = self.get_object()
        rules = pool.reservation_rules.filter(is_active=True)
        
        serializer = ReservationRuleSerializer(rules, many=True)
        return Response(serializer.data)


class ResourceTypeViewSet(viewsets.ModelViewSet):
    queryset = ResourceType.objects.filter(is_deleted=False)
    serializer_class = ResourceTypeSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category')
        is_active = self.request.query_params.get('is_active')
        
        if category:
            queryset = queryset.filter(category=category)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('sort_order', 'code')


class ResourceViewSet(viewsets.ModelViewSet):
    queryset = Resource.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ResourceListSerializer
        elif self.action == 'retrieve':
            return ResourceDetailSerializer
        elif self.action == 'create':
            return ResourceCreateSerializer
        return ResourceListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        resource_pool_id = self.request.query_params.get('resource_pool')
        resource_type_id = self.request.query_params.get('resource_type')
        status = self.request.query_params.get('status')
        location = self.request.query_params.get('location')
        search = self.request.query_params.get('search')
        
        if resource_pool_id:
            queryset = queryset.filter(resource_pool_id=resource_pool_id)
        if resource_type_id:
            queryset = queryset.filter(resource_type_id=resource_type_id)
        if status:
            queryset = queryset.filter(status=status)
        if location:
            queryset = queryset.filter(location__icontains=location)
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(code__icontains=search) |
                models.Q(description__icontains=search) |
                models.Q(ip_address__icontains=search)
            )
        
        return queryset.order_by('resource_pool', 'code')
    
    @action(detail=True, methods=['get'], url_path='availability')
    def check_availability(self, request, pk=None):
        resource = self.get_object()
        start_time = request.query_params.get('start_time')
        end_time = request.query_params.get('end_time')
        
        if start_time and end_time:
            try:
                start_time = timezone.datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                end_time = timezone.datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                
                is_available = resource.is_available(start_time, end_time)
                
                return Response({
                    'resource_id': resource.id,
                    'resource_name': resource.name,
                    'resource_code': resource.code,
                    'is_available': is_available,
                    'check_period': {
                        'start': start_time.isoformat(),
                        'end': end_time.isoformat()
                    }
                })
            except ValueError:
                return Response(
                    {'detail': '时间格式不正确'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        current_reservation = ResourceReservation.objects.filter(
            resource=resource,
            status__in=['confirmed', 'in_use'],
            start_time__lte=timezone.now(),
            end_time__gte=timezone.now(),
            is_deleted=False
        ).first()
        
        next_available_time = None
        if current_reservation:
            next_available_time = current_reservation.end_time
        
        return Response({
            'resource_id': resource.id,
            'resource_name': resource.name,
            'resource_code': resource.code,
            'status': resource.status,
            'is_available': resource.status == Resource.Status.AVAILABLE,
            'current_reservation': ResourceReservationListSerializer(current_reservation).data if current_reservation else None,
            'next_available_time': next_available_time.isoformat() if next_available_time else None
        })
    
    @action(detail=True, methods=['get'], url_path='reservations')
    def get_reservations(self, request, pk=None):
        resource = self.get_object()
        status_filter = request.query_params.get('status')
        
        reservations = resource.reservations.filter(is_deleted=False)
        if status_filter:
            reservations = reservations.filter(status=status_filter)
        
        serializer = ResourceReservationListSerializer(reservations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'], url_path='usage-log')
    def get_usage_log(self, request, pk=None):
        resource = self.get_object()
        limit = request.query_params.get('limit', 50)
        
        try:
            limit = int(limit)
        except ValueError:
            limit = 50
        
        logs = resource.usage_logs.all()[:limit]
        
        serializer = ResourceUsageLogSerializer(logs, many=True)
        return Response(serializer.data)


class ReservationRuleViewSet(viewsets.ModelViewSet):
    queryset = ReservationRule.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReservationRuleCreateSerializer
        return ReservationRuleSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        resource_pool_id = self.request.query_params.get('resource_pool')
        resource_type_id = self.request.query_params.get('resource_type')
        allowed_role_id = self.request.query_params.get('allowed_role')
        is_active = self.request.query_params.get('is_active')
        
        if resource_pool_id:
            queryset = queryset.filter(resource_pool_id=resource_pool_id)
        if resource_type_id:
            queryset = queryset.filter(resource_type_id=resource_type_id)
        if allowed_role_id:
            queryset = queryset.filter(allowed_role_id=allowed_role_id)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('priority', '-id')


class ResourceReservationViewSet(viewsets.ModelViewSet):
    queryset = ResourceReservation.objects.filter(is_deleted=False)
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ResourceReservationListSerializer
        elif self.action == 'retrieve':
            return ResourceReservationDetailSerializer
        elif self.action == 'create':
            return ResourceReservationCreateSerializer
        return ResourceReservationListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        resource_id = self.request.query_params.get('resource')
        resource_pool_id = self.request.query_params.get('resource_pool')
        requester_id = self.request.query_params.get('requester')
        status = self.request.query_params.get('status')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if resource_id:
            queryset = queryset.filter(resource_id=resource_id)
        if resource_pool_id:
            queryset = queryset.filter(resource_pool_id=resource_pool_id)
        if requester_id:
            queryset = queryset.filter(requester_id=requester_id)
        if status:
            queryset = queryset.filter(status=status)
        if date_from:
            try:
                date_from = timezone.datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                queryset = queryset.filter(start_time__gte=date_from)
            except ValueError:
                pass
        if date_to:
            try:
                date_to = timezone.datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                queryset = queryset.filter(end_time__lte=date_to)
            except ValueError:
                pass
        
        return queryset.order_by('-created_at')
    
    def generate_reservation_no(self):
        today = timezone.now()
        prefix = f'RES{today.strftime("%Y%m%d")}'
        count = ResourceReservation.objects.filter(
            reservation_no__startswith=prefix
        ).count() + 1
        return f'{prefix}{count:04d}'
    
    def check_reservation_rules(self, resource, start_time, end_time, user):
        if resource.resource_pool:
            rules = ReservationRule.objects.filter(
                resource_pool=resource.resource_pool,
                is_active=True
            ).order_by('priority')
            
            if user.role:
                user_rules = rules.filter(allowed_role=user.role)
                if user_rules.exists():
                    rule = user_rules.first()
                else:
                    rule = rules.first()
            else:
                rule = rules.first()
            
            if rule:
                duration_hours = (end_time - start_time).total_seconds() / 3600
                
                if rule.max_reservation_hours > 0 and duration_hours > rule.max_reservation_hours:
                    return False, f'预约时长超过限制，最大允许 {rule.max_reservation_hours} 小时'
                
                user_reservations = ResourceReservation.objects.filter(
                    requester=user,
                    status__in=['pending', 'confirmed', 'in_use'],
                    is_deleted=False
                ).count()
                
                if user_reservations >= rule.max_concurrent_reservations:
                    return False, f'已达到最大预约数量限制 ({rule.max_concurrent_reservations})'
                
                now = timezone.now()
                max_booking_date = now + timedelta(days=rule.advance_booking_days)
                if start_time > max_booking_date:
                    return False, f'只能提前 {rule.advance_booking_days} 天预约'
                
                return True, None, rule
        
        return True, None, None
    
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        resource = serializer.validated_data['resource']
        start_time = serializer.validated_data['start_time']
        end_time = serializer.validated_data['end_time']
        
        if start_time >= end_time:
            return Response(
                {'detail': '开始时间必须早于结束时间'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not resource.is_available(start_time, end_time):
            return Response(
                {'detail': '该资源在所选时间段已被预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        can_reserve, error_msg, rule = self.check_reservation_rules(resource, start_time, end_time, request.user)
        if not can_reserve:
            return Response(
                {'detail': error_msg},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reservation = serializer.save(
            requester=request.user,
            reservation_no=self.generate_reservation_no(),
            resource_pool=resource.resource_pool,
            requires_approval=rule.requires_approval if rule else False
        )
        
        if reservation.requires_approval:
            reservation.status = ResourceReservation.Status.PENDING
        else:
            reservation.status = ResourceReservation.Status.CONFIRMED
        
        reservation.save()
        
        headers = self.get_success_headers(serializer.data)
        return Response(
            ResourceReservationDetailSerializer(reservation).data,
            status=status.HTTP_201_CREATED,
            headers=headers
        )
    
    @action(detail=True, methods=['post'], url_path='approve')
    def approve_reservation(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ResourceReservation.Status.PENDING:
            return Response(
                {'detail': '只有待审批的预约才能审批'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reservation.status = ResourceReservation.Status.CONFIRMED
        reservation.approved_by = request.user
        reservation.approved_at = timezone.now()
        reservation.save()
        
        serializer = ResourceReservationDetailSerializer(reservation)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='reject')
    def reject_reservation(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ResourceReservation.Status.PENDING:
            return Response(
                {'detail': '只有待审批的预约才能驳回'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comment = request.data.get('comment', '')
        
        reservation.status = ResourceReservation.Status.REJECTED
        reservation.approved_by = request.user
        reservation.approved_at = timezone.now()
        reservation.approval_comment = comment
        reservation.save()
        
        serializer = ResourceReservationDetailSerializer(reservation)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel_reservation(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status not in [ResourceReservation.Status.PENDING, ResourceReservation.Status.CONFIRMED]:
            return Response(
                {'detail': '只有待审批或已确认的预约才能取消'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reservation.status = ResourceReservation.Status.CANCELLED
        reservation.save()
        
        serializer = ResourceReservationDetailSerializer(reservation)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='scan-qr')
    def scan_qr_code(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ResourceReservation.Status.CONFIRMED:
            return Response(
                {'detail': '只有已确认的预约才能使用'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        now = timezone.now()
        if now < reservation.start_time:
            return Response(
                {'detail': '预约时间未到'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        qr_code = request.data.get('qr_code')
        action = request.data.get('action', 'power_on')
        scan_device = request.data.get('scan_device')
        scan_location = request.data.get('scan_location')
        
        if qr_code != reservation.resource.qr_code:
            return Response(
                {'detail': '二维码不匹配'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            reservation.qr_scanned = True
            reservation.scanned_at = now
            reservation.scan_device = scan_device
            
            if action == 'power_on':
                reservation.status = ResourceReservation.Status.IN_USE
                reservation.actual_start_time = now
                reservation.power_on_time = now
                
                reservation.resource.status = Resource.Status.IN_USE
                reservation.resource.save()
                
                ResourceUsageLog.objects.create(
                    resource=reservation.resource,
                    reservation=reservation,
                    user=request.user,
                    action='power_on',
                    start_time=now,
                    qr_code_scanned=qr_code,
                    scan_device=scan_device,
                    scan_location=scan_location
                )
            
            reservation.save()
        
        serializer = ResourceReservationDetailSerializer(reservation)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], url_path='power-off')
    def power_off(self, request, pk=None):
        reservation = self.get_object()
        
        if reservation.status != ResourceReservation.Status.IN_USE:
            return Response(
                {'detail': '只有使用中的预约才能关机'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            now = timezone.now()
            reservation.power_off_time = now
            reservation.end_usage()
            
            latest_log = ResourceUsageLog.objects.filter(
                reservation=reservation,
                action='power_on'
            ).order_by('-created_at').first()
            
            if latest_log:
                latest_log.end_time = now
                latest_log.duration_hours = (now - latest_log.start_time).total_seconds() / 3600
                latest_log.save()
            
            ResourceUsageLog.objects.create(
                resource=reservation.resource,
                reservation=reservation,
                user=request.user,
                action='power_off'
            )
        
        serializer = ResourceReservationDetailSerializer(reservation)
        return Response(serializer.data)


class ResourceUsageLogViewSet(viewsets.ModelViewSet):
    queryset = ResourceUsageLog.objects.filter(is_deleted=False)
    serializer_class = ResourceUsageLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'head']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        resource_id = self.request.query_params.get('resource')
        reservation_id = self.request.query_params.get('reservation')
        user_id = self.request.query_params.get('user')
        action = self.request.query_params.get('action')
        
        if resource_id:
            queryset = queryset.filter(resource_id=resource_id)
        if reservation_id:
            queryset = queryset.filter(reservation_id=reservation_id)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if action:
            queryset = queryset.filter(action=action)
        
        return queryset.order_by('-created_at')


class QRScanViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['post'], url_path='scan')
    def scan(self, request):
        serializer = ScanQRSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        qr_code = serializer.validated_data['qr_code']
        action = serializer.validated_data['action']
        scan_device = serializer.validated_data.get('scan_device')
        scan_location = serializer.validated_data.get('scan_location')
        
        try:
            resource = Resource.objects.get(qr_code=qr_code, is_deleted=False)
        except Resource.DoesNotExist:
            return Response(
                {'detail': '未找到对应资源'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        now = timezone.now()
        
        if action == 'check':
            current_reservation = ResourceReservation.objects.filter(
                resource=resource,
                status__in=['confirmed', 'in_use'],
                start_time__lte=now,
                end_time__gte=now,
                is_deleted=False
            ).first()
            
            return Response({
                'resource': ResourceDetailSerializer(resource).data,
                'current_reservation': ResourceReservationListSerializer(current_reservation).data if current_reservation else None,
                'can_use': current_reservation is not None and current_reservation.requester == request.user
            })
        
        if action == 'power_on':
            current_reservation = ResourceReservation.objects.filter(
                resource=resource,
                status=ResourceReservation.Status.CONFIRMED,
                start_time__lte=now,
                end_time__gte=now,
                is_deleted=False
            ).first()
            
            if not current_reservation:
                return Response(
                    {'detail': '当前没有有效的预约'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if current_reservation.requester != request.user:
                return Response(
                    {'detail': '您不是该预约的申请人'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            with transaction.atomic():
                current_reservation.status = ResourceReservation.Status.IN_USE
                current_reservation.qr_scanned = True
                current_reservation.scanned_at = now
                current_reservation.scan_device = scan_device
                current_reservation.actual_start_time = now
                current_reservation.power_on_time = now
                current_reservation.save()
                
                resource.status = Resource.Status.IN_USE
                resource.save()
                
                ResourceUsageLog.objects.create(
                    resource=resource,
                    reservation=current_reservation,
                    user=request.user,
                    action='power_on',
                    start_time=now,
                    qr_code_scanned=qr_code,
                    scan_device=scan_device,
                    scan_location=scan_location
                )
            
            return Response({
                'message': '开机成功',
                'reservation': ResourceReservationDetailSerializer(current_reservation).data
            })
        
        if action == 'power_off':
            current_reservation = ResourceReservation.objects.filter(
                resource=resource,
                status=ResourceReservation.Status.IN_USE,
                is_deleted=False
            ).first()
            
            if not current_reservation:
                return Response(
                    {'detail': '该资源当前没有使用中的预约'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            with transaction.atomic():
                current_reservation.power_off_time = now
                current_reservation.end_usage()
                
                latest_log = ResourceUsageLog.objects.filter(
                    reservation=current_reservation,
                    action='power_on'
                ).order_by('-created_at').first()
                
                if latest_log:
                    latest_log.end_time = now
                    latest_log.duration_hours = (now - latest_log.start_time).total_seconds() / 3600
                    latest_log.save()
                
                ResourceUsageLog.objects.create(
                    resource=resource,
                    reservation=current_reservation,
                    user=request.user,
                    action='power_off'
                )
            
            return Response({
                'message': '关机成功',
                'reservation': ResourceReservationDetailSerializer(current_reservation).data
            })
        
        return Response(
            {'detail': '未知操作'},
            status=status.HTTP_400_BAD_REQUEST
        )
