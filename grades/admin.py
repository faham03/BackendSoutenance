from django.contrib import admin
from .models import Grade, GradeClaim

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'value', 'evaluation_type', 'evaluation_date', 'status', 'created_by')
    list_filter = ('evaluation_type', 'status', 'semester', 'course', 'created_by')
    search_fields = ('student__username', 'course__code', 'course__title')
    readonly_fields = ('created_at',)

@admin.register(GradeClaim)
class GradeClaimAdmin(admin.ModelAdmin):
    list_display = ('student', 'grade', 'status', 'created_at', 'responded_by')
    list_filter = ('status', 'created_at')
    search_fields = ('student__username', 'grade__course__code')
    readonly_fields = ('created_at',)