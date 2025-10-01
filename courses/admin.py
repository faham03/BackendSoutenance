from django.contrib import admin
from .models import Filiere, Annee, Room, Course, Schedule, Event

@admin.register(Filiere)
class FiliereAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Annee)
class AnneeAdmin(admin.ModelAdmin):
    list_display = ('name', 'filiere', 'is_active')
    list_filter = ('filiere', 'is_active')
    search_fields = ('name', 'filiere__name')

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_type', 'capacity', 'is_available')
    list_filter = ('room_type', 'is_available')
    search_fields = ('name',)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'filiere', 'level', 'credits')
    list_filter = ('filiere', 'level')
    search_fields = ('code', 'title', 'filiere__name')

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('course', 'day', 'start_time', 'end_time', 'room', 'is_active')
    list_filter = ('day', 'course_type', 'is_active', 'room')
    search_fields = ('course__code', 'course__title', 'room__name')

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_type', 'room', 'date', 'start_time', 'end_time', 'is_active')
    list_filter = ('event_type', 'date', 'is_active', 'room')
    search_fields = ('title', 'description', 'room__name')
    readonly_fields = ('created_at',)