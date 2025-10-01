from rest_framework import routers
from .views import RequestViewSet
from django.urls import path, include

router = routers.DefaultRouter()
router.register(r"requests", RequestViewSet)

urlpatterns = [
    path("", include(router.urls)),
]