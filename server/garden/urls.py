from django.urls import include, path
from rest_framework.routers import DefaultRouter

from garden.apis import AmendmentViewSet, DiseaseViewSet, RoseViewSet

router = DefaultRouter()
router.register("roses", RoseViewSet)
router.register("amendments", AmendmentViewSet)
router.register("diseases", DiseaseViewSet)

urlpatterns = [path("", include(router.urls))]
