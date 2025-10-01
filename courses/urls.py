from rest_framework import routers
from .views import FiliereViewSet, AnneeViewSet, RoomViewSet, CourseViewSet, ScheduleViewSet, EventViewSet
from django.urls import path, include

router = routers.DefaultRouter()
router.register(r"filieres", FiliereViewSet)
router.register(r"annees", AnneeViewSet)
router.register(r"rooms", RoomViewSet)
router.register(r"courses", CourseViewSet)
router.register(r"schedules", ScheduleViewSet)
router.register(r"events", EventViewSet)

urlpatterns = [
    path("", include(router.urls)),
]