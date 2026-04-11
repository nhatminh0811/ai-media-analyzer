from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'uploads', api_views.MediaUploadViewSet, basename='upload')
router.register(r'analyze', api_views.AnalyzeViewSet, basename='analyze')
router.register(r'producers', api_views.ProducerViewSet, basename='producer')
router.register(r'products', api_views.ProductViewSet, basename='product')
router.register(r'inventory', api_views.InventoryViewSet, basename='inventory')
router.register(r'customers', api_views.CustomerViewSet, basename='customer')
router.register(r'orders', api_views.OrderViewSet, basename='order')
router.register(r'purchase-history', api_views.PurchaseHistoryViewSet, basename='purchase-history')
router.register(r'predictions', api_views.ProductPredictionViewSet, basename='prediction')
router.register(r'overrides', api_views.UserOverrideViewSet, basename='override')
router.register(r'models', api_views.ModelVersionViewSet, basename='model-version')
router.register(r'interactions', api_views.InteractionLogViewSet, basename='interaction')
router.register(r'admin', api_views.AdminDashboardViewSet, basename='admin')

urlpatterns = [
    path('', include(router.urls)),
]
