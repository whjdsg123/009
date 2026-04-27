from rest_framework import serializers
from .models import (
    ResourcePool, ResourceType, Resource, ReservationRule,
    ResourceReservation, ResourceUsageLog
)
from apps.users.serializers import UserSerializer


class ResourcePoolSerializer(serializers.ModelSerializer):
    manager = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ResourcePool
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ResourceTypeSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    
    class Meta:
        model = ResourceType
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ResourceListSerializer(serializers.ModelSerializer):
    resource_pool = ResourcePoolSerializer(read_only=True)
    resource_type = ResourceTypeSerializer(read_only=True)
    manager = UserSerializer(source='resource_pool.manager', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Resource
        fields = [
            'id', 'resource_pool', 'resource_type', 'manager',
            'name', 'code', 'description', 'status', 'status_display',
            'location', 'rack_position', 'ip_address', 'mac_address',
            'hostname', 'qr_code', 'serial_number', 'asset_number',
            'specifications', 'tags', 'purchase_date', 'warranty_expiry',
            'total_usage_hours', 'last_maintenance_date', 'next_maintenance_date',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['total_usage_hours', 'created_at', 'updated_at']


class ResourceDetailSerializer(serializers.ModelSerializer):
    resource_pool = ResourcePoolSerializer(read_only=True)
    resource_type = ResourceTypeSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Resource
        fields = '__all__'
        read_only_fields = ['total_usage_hours', 'created_at', 'updated_at']


class ResourceCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = [
            'resource_pool', 'resource_type', 'name', 'code', 'description',
            'location', 'rack_position', 'ip_address', 'mac_address',
            'hostname', 'qr_code', 'serial_number', 'asset_number',
            'specifications', 'tags', 'purchase_date', 'warranty_expiry',
            'next_maintenance_date'
        ]
    
    def create(self, validated_data):
        validated_data['status'] = Resource.Status.AVAILABLE
        return super().create(validated_data)


class ReservationRuleSerializer(serializers.ModelSerializer):
    resource_pool = ResourcePoolSerializer(read_only=True)
    resource_type = ResourceTypeSerializer(read_only=True)
    allowed_role_name = serializers.CharField(source='allowed_role.get_name_display', read_only=True)
    approval_role_name = serializers.CharField(source='approval_role.get_name_display', read_only=True)
    
    class Meta:
        model = ReservationRule
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ReservationRuleCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReservationRule
        fields = [
            'resource_pool', 'resource_type', 'allowed_role',
            'max_reservation_hours', 'max_concurrent_reservations',
            'advance_booking_days', 'requires_approval', 'approval_role',
            'is_active', 'priority'
        ]


class ResourceReservationListSerializer(serializers.ModelSerializer):
    resource = ResourceListSerializer(read_only=True)
    resource_pool = ResourcePoolSerializer(read_only=True)
    requester = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ResourceReservation
        fields = [
            'id', 'resource', 'resource_pool', 'requester', 'approved_by',
            'reservation_no', 'title', 'description', 'start_time', 'end_time',
            'actual_start_time', 'actual_end_time', 'actual_usage_hours',
            'status', 'status_display', 'requires_approval',
            'qr_scanned', 'scanned_at', 'scan_device',
            'power_on_time', 'power_off_time',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['reservation_no', 'actual_usage_hours', 'created_at', 'updated_at']


class ResourceReservationDetailSerializer(serializers.ModelSerializer):
    resource = ResourceDetailSerializer(read_only=True)
    resource_pool = ResourcePoolSerializer(read_only=True)
    requester = UserSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ResourceReservation
        fields = '__all__'
        read_only_fields = ['reservation_no', 'actual_usage_hours', 'created_at', 'updated_at']


class ResourceReservationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResourceReservation
        fields = [
            'resource', 'title', 'description', 'start_time', 'end_time'
        ]


class ResourceUsageLogSerializer(serializers.ModelSerializer):
    resource = ResourceListSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = ResourceUsageLog
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ResourceAvailabilitySerializer(serializers.Serializer):
    resource_id = serializers.IntegerField()
    resource_name = serializers.CharField()
    resource_code = serializers.CharField()
    is_available = serializers.BooleanField()
    next_available_time = serializers.DateTimeField(required=False, allow_null=True)
    current_reservation = ResourceReservationListSerializer(required=False, allow_null=True)


class ScanQRSerializer(serializers.Serializer):
    qr_code = serializers.CharField(required=True)
    action = serializers.ChoiceField(choices=['power_on', 'power_off', 'check'], required=True)
    scan_device = serializers.CharField(required=False, allow_null=True)
    scan_location = serializers.CharField(required=False, allow_null=True)
