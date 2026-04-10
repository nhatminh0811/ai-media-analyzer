from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('upload/', views.upload_view, name='upload'),
    path('gallery/', views.gallery_view, name='gallery'),
    path('detail/<int:upload_id>/', views.detail_view, name='detail'),
    path('delete/<int:upload_id>/', views.delete_view, name='delete'),
    path('health/', views.health_check, name='health'),
]