from django.contrib import admin
from .models import Request

@admin.register(Request)
class RequestAdmin(admin.ModelAdmin):
    list_display = ('title', 'requester', 'type_request', 'status', 'created_at', 'processed_by')
    list_filter = ('type_request', 'status', 'created_at')
    search_fields = ('title', 'requester__username', 'description')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('status',)