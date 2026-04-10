from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'uploads', api_views.MediaUploadViewSet, basename='upload')
router.register(r'analyze', api_views.AnalyzeViewSet, basename='analyze')

urlpatterns = [
    path('', include(router.urls)),
]