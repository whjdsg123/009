from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from .models import (
    ResourcePool, ResourceType, Resource, ReservationRule,
    ResourceReservation, ResourceUsageLog
)
from apps.users.models import User, Role


class ReservationService:
    @staticmethod
    def get_applicable_rules(resource, user):
        """
        获取适用的预约规则
        """
        rules = ReservationRule.objects.filter(
            resource_pool=resource.resource_pool,
            is_active=True
        ).order_by('priority')
        
        if not rules.exists():
            return None
        
        if user and user.role:
            user_rules = rules.filter(allowed_role=user.role)
            if user_rules.exists():
                return user_rules.first()
        
        return rules.first()
    
    @staticmethod
    def check_reservation_permission(resource, user, start_time, end_time):
        """
        检查预约权限 - 按角色分级预约
        """
        rule = ReservationService.get_applicable_rules(resource, user)
        
        if not rule:
            return True, None, None
        
        duration_hours = (end_time - start_time).total_seconds() / 3600
        
        if rule.max_reservation_hours > 0 and duration_hours > rule.max_reservation_hours:
            return (
                False,
                f'预约时长超过限制，最大允许 {rule.max_reservation_hours} 小时',
                None
            )
        
        user_active_reservations = ResourceReservation.objects.filter(
            requester=user,
            status__in=['pending', 'confirmed', 'in_use'],
            is_deleted=False
        ).count()
        
        if user_active_reservations >= rule.max_concurrent_reservations:
            return (
                False,
                f'已达到最大预约数量限制 ({rule.max_concurrent_reservations})',
                None
            )
        
        now = timezone.now()
        max_booking_date = now + timedelta(days=rule.advance_booking_days)
        if start_time > max_booking_date:
            return (
                False,
                f'只能提前 {rule.advance_booking_days} 天预约',
                None
            )
        
        return True, None, rule
    
    @staticmethod
    def check_resource_availability(resource, start_time, end_time, exclude_reservation_id=None):
        """
        检查资源可用性
        """
        overlapping = ResourceReservation.objects.filter(
            resource=resource,
            status__in=['confirmed', 'in_use'],
            start_time__lt=end_time,
            end_time__gt=start_time,
            is_deleted=False
        )
        
        if exclude_reservation_id:
            overlapping = overlapping.exclude(id=exclude_reservation_id)
        
        return not overlapping.exists(), overlapping.first()
    
    @staticmethod
    @transaction.atomic
    def create_reservation(resource, user, start_time, end_time, title, description=''):
        """
        创建预约申请
        """
        can_permit, error_msg, rule = ReservationService.check_reservation_permission(
            resource, user, start_time, end_time
        )
        
        if not can_permit:
            raise ValueError(error_msg)
        
        available, conflict = ReservationService.check_resource_availability(
            resource, start_time, end_time
        )
        
        if not available:
            raise ValueError(f'资源在所选时间段已被预约，冲突预约: {conflict.title}')
        
        reservation_no = ReservationService._generate_reservation_no()
        
        requires_approval = rule.requires_approval if rule else False
        
        reservation = ResourceReservation.objects.create(
            resource=resource,
            resource_pool=resource.resource_pool,
            requester=user,
            reservation_no=reservation_no,
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            requires_approval=requires_approval,
            status=ResourceReservation.Status.PENDING if requires_approval else ResourceReservation.Status.CONFIRMED
        )
        
        return reservation
    
    @staticmethod
    def _generate_reservation_no():
        """
        生成预约单号
        """
        from datetime import datetime
        today = timezone.now()
        prefix = f'RES{today.strftime("%Y%m%d")}'
        
        count = ResourceReservation.objects.filter(
            reservation_no__startswith=prefix
        ).count() + 1
        
        return f'{prefix}{count:04d}'
    
    @staticmethod
    @transaction.atomic
    def approve_reservation(reservation, user, comment=''):
        """
        审批通过预约
        """
        if reservation.status != ResourceReservation.Status.PENDING:
            raise ValueError('只有待审批的预约才能审批')
        
        reservation.status = ResourceReservation.Status.CONFIRMED
        reservation.approved_by = user
        reservation.approved_at = timezone.now()
        reservation.approval_comment = comment
        reservation.save()
        
        return reservation
    
    @staticmethod
    @transaction.atomic
    def reject_reservation(reservation, user, reason=''):
        """
        驳回预约
        """
        if reservation.status != ResourceReservation.Status.PENDING:
            raise ValueError('只有待审批的预约才能驳回')
        
        reservation.status = ResourceReservation.Status.REJECTED
        reservation.approved_by = user
        reservation.approved_at = timezone.now()
        reservation.approval_comment = reason
        reservation.save()
        
        return reservation
    
    @staticmethod
    @transaction.atomic
    def cancel_reservation(reservation, user, reason=''):
        """
        取消预约
        """
        if reservation.status not in [
            ResourceReservation.Status.PENDING,
            ResourceReservation.Status.CONFIRMED
        ]:
            raise ValueError('只有待审批或已确认的预约才能取消')
        
        reservation.status = ResourceReservation.Status.CANCELLED
        reservation.save()
        
        return reservation


class QRCodeService:
    """
    二维码扫码核验服务
    """
    
    @staticmethod
    def verify_qr_code(qr_code, user):
        """
        核验二维码
        """
        try:
            resource = Resource.objects.get(qr_code=qr_code, is_deleted=False)
        except Resource.DoesNotExist:
            raise ValueError('无效的二维码，未找到对应资源')
        
        now = timezone.now()
        
        current_reservation = ResourceReservation.objects.filter(
            resource=resource,
            status=ResourceReservation.Status.CONFIRMED,
            start_time__lte=now,
            end_time__gte=now,
            is_deleted=False
        ).first()
        
        if not current_reservation:
            active_reservation = ResourceReservation.objects.filter(
                resource=resource,
                status=ResourceReservation.Status.IN_USE,
                is_deleted=False
            ).first()
            
            if active_reservation:
                return {
                    'resource': resource,
                    'reservation': active_reservation,
                    'can_use': active_reservation.requester == user,
                    'is_in_use': True,
                    'message': '资源正在使用中'
                }
            
            return {
                'resource': resource,
                'reservation': None,
                'can_use': False,
                'is_in_use': False,
                'message': '当前没有有效的预约'
            }
        
        if current_reservation.requester != user:
            return {
                'resource': resource,
                'reservation': current_reservation,
                'can_use': False,
                'is_in_use': False,
                'message': '您不是该预约的申请人'
            }
        
        return {
            'resource': resource,
            'reservation': current_reservation,
            'can_use': True,
            'is_in_use': False,
            'message': '验证通过，可以使用'
        }
    
    @staticmethod
    @transaction.atomic
    def power_on_by_qr(qr_code, user, scan_device=None, scan_location=None):
        """
        通过二维码开机
        """
        verification = QRCodeService.verify_qr_code(qr_code, user)
        
        if not verification['can_use']:
            raise ValueError(verification['message'])
        
        resource = verification['resource']
        reservation = verification['reservation']
        
        if not reservation:
            raise ValueError('没有有效的预约')
        
        if reservation.status == ResourceReservation.Status.IN_USE:
            raise ValueError('资源已在使用中')
        
        now = timezone.now()
        
        reservation.status = ResourceReservation.Status.IN_USE
        reservation.qr_scanned = True
        reservation.scanned_at = now
        reservation.scan_device = scan_device
        reservation.actual_start_time = now
        reservation.power_on_time = now
        reservation.save()
        
        resource.status = Resource.Status.IN_USE
        resource.save()
        
        ResourceUsageLog.objects.create(
            resource=resource,
            reservation=reservation,
            user=user,
            action='power_on',
            start_time=now,
            qr_code_scanned=qr_code,
            scan_device=scan_device,
            scan_location=scan_location
        )
        
        return {
            'resource': resource,
            'reservation': reservation,
            'message': '开机成功'
        }
    
    @staticmethod
    @transaction.atomic
    def power_off_by_qr(qr_code, user, scan_device=None, scan_location=None):
        """
        通过二维码关机
        """
        try:
            resource = Resource.objects.get(qr_code=qr_code, is_deleted=False)
        except Resource.DoesNotExist:
            raise ValueError('无效的二维码，未找到对应资源')
        
        active_reservation = ResourceReservation.objects.filter(
            resource=resource,
            status=ResourceReservation.Status.IN_USE,
            is_deleted=False
        ).first()
        
        if not active_reservation:
            raise ValueError('资源当前不在使用中')
        
        if active_reservation.requester != user:
            raise ValueError('您不是当前使用该资源的用户')
        
        now = timezone.now()
        
        latest_log = ResourceUsageLog.objects.filter(
            reservation=active_reservation,
            action='power_on'
        ).order_by('-created_at').first()
        
        if latest_log:
            latest_log.end_time = now
            duration = (now - latest_log.start_time).total_seconds()
            latest_log.duration_hours = round(duration / 3600, 2)
            latest_log.save()
        
        active_reservation.power_off_time = now
        active_reservation.end_usage()
        
        resource.status = Resource.Status.AVAILABLE
        resource.save()
        
        ResourceUsageLog.objects.create(
            resource=resource,
            reservation=active_reservation,
            user=user,
            action='power_off'
        )
        
        return {
            'resource': resource,
            'reservation': active_reservation,
            'message': '关机成功',
            'usage_hours': active_reservation.actual_usage_hours
        }
    
    @staticmethod
    def generate_qr_data(resource):
        """
        生成二维码数据
        """
        import json
        
        qr_data = {
            'resource_id': resource.id,
            'resource_code': resource.code,
            'resource_name': resource.name,
            'qr_code': resource.qr_code,
            'timestamp': timezone.now().isoformat()
        }
        
        return json.dumps(qr_data)


class ResourceStatsService:
    """
    资源统计服务
    """
    
    @staticmethod
    def get_resource_usage_stats(resource, start_date=None, end_date=None):
        """
        获取资源使用统计
        """
        if not start_date:
            start_date = timezone.now() - timedelta(days=30)
        if not end_date:
            end_date = timezone.now()
        
        reservations = ResourceReservation.objects.filter(
            resource=resource,
            status=ResourceReservation.Status.COMPLETED,
            actual_end_time__gte=start_date,
            actual_end_time__lte=end_date,
            is_deleted=False
        )
        
        total_usage_hours = sum(r.actual_usage_hours for r in reservations)
        reservation_count = reservations.count()
        
        logs = ResourceUsageLog.objects.filter(
            resource=resource,
            action='power_on',
            start_time__gte=start_date,
            start_time__lte=end_date
        )
        
        usage_by_user = {}
        for log in logs:
            if log.user:
                username = log.user.username
                if username not in usage_by_user:
                    usage_by_user[username] = {
                        'count': 0,
                        'total_hours': 0
                    }
                usage_by_user[username]['count'] += 1
                if log.duration_hours:
                    usage_by_user[username]['total_hours'] += log.duration_hours
        
        return {
            'resource_id': resource.id,
            'resource_name': resource.name,
            'resource_code': resource.code,
            'total_usage_hours': total_usage_hours,
            'reservation_count': reservation_count,
            'usage_by_user': usage_by_user,
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            }
        }
    
    @staticmethod
    def get_pool_stats(resource_pool):
        """
        获取资源池统计
        """
        resources = Resource.objects.filter(resource_pool=resource_pool, is_deleted=False)
        
        total_count = resources.count()
        available_count = resources.filter(status=Resource.Status.AVAILABLE).count()
        in_use_count = resources.filter(status=Resource.Status.IN_USE).count()
        maintenance_count = resources.filter(status=Resource.Status.MAINTENANCE).count()
        
        active_reservations = ResourceReservation.objects.filter(
            resource_pool=resource_pool,
            status__in=['pending', 'confirmed', 'in_use'],
            is_deleted=False
        ).count()
        
        return {
            'pool_id': resource_pool.id,
            'pool_name': resource_pool.name,
            'total_resources': total_count,
            'available_count': available_count,
            'in_use_count': in_use_count,
            'maintenance_count': maintenance_count,
            'active_reservations': active_reservations
        }
