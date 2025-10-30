import logging
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import (
    ProductViewSet,
    OrderViewSet,
    AttributeViewSet,
    AttributeValueViewSet,
    ChargeViewSet,
    RegisterView,
    download_invoice
)

logger = logging.getLogger(__name__)

router = DefaultRouter()

try:
    router.register(r'products', ProductViewSet, basename="product")
    router.register(r'orders', OrderViewSet, basename="order")
    router.register(r'attributes', AttributeViewSet, basename="attribute")
    router.register(r'attribute-values', AttributeValueViewSet, basename="attributevalue")
    router.register(r'charges', ChargeViewSet, basename="charge")
except Exception as e:
    logger.error(f"Error registering viewsets in urls.py: {e}", exc_info=True)

urlpatterns = [
    path('', include(router.urls)),

    path('register/', RegisterView.as_view(), name='register'),

    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('orders/<int:order_id>/invoice/', download_invoice, name='download_invoice'),

]
