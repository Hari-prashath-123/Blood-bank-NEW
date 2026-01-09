from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, BloodBank, Hospital, BloodInventory, BloodRequest, Donation


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom User Admin with role field
    """
    list_display = ['username', 'email', 'role', 'first_name', 'last_name', 'is_active', 'is_staff']
    list_filter = ['role', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone_number']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone_number', 'address')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone_number', 'address', 'email', 'first_name', 'last_name')
        }),
    )


@admin.register(BloodBank)
class BloodBankAdmin(admin.ModelAdmin):
    """
    Blood Bank Admin
    """
    list_display = ['blood_bank_name', 'phone_number', 'email', 'license_number', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'established_date']
    search_fields = ['blood_bank_name', 'email', 'phone_number', 'license_number', 'address']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'blood_bank_name', 'license_number', 'established_date', 'is_active')
        }),
        ('Location', {
            'fields': ('latitude', 'longitude', 'address')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'email', 'website')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    """
    Hospital Admin
    """
    list_display = ['hospital_name', 'phone_number', 'email', 'registration_number', 'bed_capacity', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['hospital_name', 'email', 'phone_number', 'registration_number', 'address']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'hospital_name', 'registration_number', 'bed_capacity', 'is_active')
        }),
        ('Location', {
            'fields': ('latitude', 'longitude', 'address')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'email')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(BloodInventory)
class BloodInventoryAdmin(admin.ModelAdmin):
    """
    Blood Inventory Admin
    """
    list_display = ['blood_bank', 'blood_group', 'total_units', 'expiry_date', 'status', 'batch_number', 'last_updated']
    list_filter = ['blood_group', 'status', 'expiry_date', 'blood_bank']
    search_fields = ['blood_bank__blood_bank_name', 'batch_number', 'blood_group']
    readonly_fields = ['created_at', 'last_updated']
    ordering = ['expiry_date', 'blood_bank']
    date_hierarchy = 'expiry_date'
    
    fieldsets = (
        ('Blood Bank', {
            'fields': ('blood_bank',)
        }),
        ('Blood Details', {
            'fields': ('blood_group', 'total_units', 'status', 'batch_number')
        }),
        ('Dates', {
            'fields': ('collected_date', 'expiry_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_updated'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        queryset = super().get_queryset(request)
        queryset = queryset.select_related('blood_bank')
        return queryset


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    """
    Blood Request Admin
    """
    list_display = ['hospital', 'blood_bank', 'blood_group', 'units_needed', 'status', 'is_emergency', 'requested_date']
    list_filter = ['status', 'is_emergency', 'blood_group', 'requested_date']
    search_fields = ['hospital__name', 'blood_bank__name', 'reason']
    readonly_fields = ['requested_date']
    ordering = ['-is_emergency', '-requested_date']
    date_hierarchy = 'requested_date'
    
    fieldsets = (
        ('Request Details', {
            'fields': ('hospital', 'blood_bank', 'blood_group', 'units_needed', 'is_emergency')
        }),
        ('Status Information', {
            'fields': ('status', 'reason', 'remarks')
        }),
        ('Dates', {
            'fields': ('requested_date', 'approved_date', 'delivered_date')
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        queryset = super().get_queryset(request)
        queryset = queryset.select_related('hospital', 'blood_bank')
        return queryset
    
    actions = ['mark_as_approved', 'mark_as_delivered', 'mark_as_rejected']
    
    def mark_as_approved(self, request, queryset):
        """Bulk action to mark requests as approved"""
        from django.utils import timezone
        updated = queryset.update(status='Approved', approved_date=timezone.now())
        self.message_user(request, f"{updated} request(s) marked as approved.")
    mark_as_approved.short_description = "Mark selected requests as Approved"
    
    def mark_as_delivered(self, request, queryset):
        """Bulk action to mark requests as delivered"""
        from django.utils import timezone
        updated = queryset.update(status='Delivered', delivered_date=timezone.now())
        self.message_user(request, f"{updated} request(s) marked as delivered.")
    mark_as_delivered.short_description = "Mark selected requests as Delivered"
    
    def mark_as_rejected(self, request, queryset):
        """Bulk action to mark requests as rejected"""
        updated = queryset.update(status='Rejected')
        self.message_user(request, f"{updated} request(s) marked as rejected.")
    mark_as_rejected.short_description = "Mark selected requests as Rejected"


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    """
    Donation Admin
    """
    list_display = ['donor', 'blood_bank', 'blood_group', 'units_donated', 'date_donated', 'next_eligible_date', 'is_eligible']
    list_filter = ['blood_group', 'is_eligible', 'date_donated', 'blood_bank']
    search_fields = ['donor__username', 'donor__email', 'blood_bank__blood_bank_name']
    readonly_fields = ['created_at']
    ordering = ['-date_donated']
    date_hierarchy = 'date_donated'
    
    fieldsets = (
        ('Donation Details', {
            'fields': ('donor', 'blood_bank', 'blood_group', 'units_donated', 'date_donated')
        }),
        ('Health Metrics', {
            'fields': ('hemoglobin_level', 'blood_pressure', 'weight', 'is_eligible')
        }),
        ('Next Donation', {
            'fields': ('next_eligible_date',)
        }),
        ('Additional Information', {
            'fields': ('notes', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        queryset = super().get_queryset(request)
        queryset = queryset.select_related('donor', 'blood_bank')
        return queryset
