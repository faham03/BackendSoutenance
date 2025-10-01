from rest_framework import routers
from .views import GradeViewSet, GradeClaimViewSet
from django.urls import path, include

router = routers.DefaultRouter()
router.register(r"grades", GradeViewSet)
router.register(r"claims", GradeClaimViewSet)

urlpatterns = [
    path("", include(router.urls)),
]