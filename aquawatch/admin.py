from django.contrib import admin
from .models import WaterLevel, WaterClarity, ESP32Device

# Register your models here.

@admin.register(WaterLevel)
class WaterLevelAdmin(admin.ModelAdmin):
    list_display = ('location', 'level', 'timestamp', 'get_status')
    list_filter = ('location', 'timestamp')
    search_fields = ('location', 'notes')
    readonly_fields = ('timestamp',)
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)
    
    fieldsets = (
        ('Reading Information', {
            'fields': ('location', 'level', 'timestamp')
        }),
        ('Additional Information', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def get_status(self, obj):
        if obj.level < 20:
            return 'Critical'
        elif obj.level < 40:
            return 'Low'
        elif obj.level < 80:
            return 'Normal'
        else:
            return 'High'
    get_status.short_description = 'Status'
    get_status.admin_order_field = 'level'

@admin.register(WaterClarity)
class WaterClarityAdmin(admin.ModelAdmin):
    list_display = ('location', 'clarity', 'timestamp', 'get_status')
    list_filter = ('location', 'timestamp')
    search_fields = ('location', 'notes')
    readonly_fields = ('timestamp',)
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)
    
    fieldsets = (
        ('Reading Information', {
            'fields': ('location', 'clarity', 'timestamp')
        }),
        ('Additional Information', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def get_status(self, obj):
        if obj.clarity >= 80:
            return 'Excellent'
        elif obj.clarity >= 60:
            return 'Good'
        elif obj.clarity >= 40:
            return 'Fair'
        else:
            return 'Poor'
    get_status.short_description = 'Status'
    get_status.admin_order_field = 'clarity'


@admin.register(ESP32Device)
class ESP32DeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'is_active', 'api_key', 'created_at', 'last_used')
    list_filter = ('is_active', 'location', 'created_at')
    search_fields = ('name', 'location', 'api_key')
    readonly_fields = ('api_key', 'created_at', 'last_used')
    actions = ['regenerate_api_keys']
    ordering = ('-created_at',)
    fieldsets = (
        ('Device Information', {
            'fields': ('name', 'location', 'description')
        }),
        ('Status', {
            'fields': ('is_active', 'last_used')
        }),
        ('Credentials', {
            'fields': ('api_key', 'created_at'),
            'description': 'Copy this key into your ESP32 firmware.'
        }),
    )

    @admin.action(description="Regenerate API keys for selected devices")
    def regenerate_api_keys(self, request, queryset):
        updated = 0
        for device in queryset:
            device.generate_new_key()
            updated += 1
        self.message_user(request, f"Regenerated API keys for {updated} device(s).")
