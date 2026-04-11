from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('upload/', views.upload_view, name='upload'),
    path('gallery/', views.gallery_view, name='gallery'),
    path('detail/<int:upload_id>/', views.detail_view, name='detail'),
    path('delete/<int:upload_id>/', views.delete_view, name='delete'),
    path('health/', views.health_check, name='health'),
    
    path('marketplace/', views.marketplace_home, name='marketplace_home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('order/<int:order_id>/confirmation/', views.order_confirmation, name='order_confirmation'),
    path('orders/', views.my_orders, name='my_orders'),
    path('order/<int:order_id>/reorder/', views.quick_reorder, name='quick_reorder'),
    
    path('producer/', views.producer_dashboard, name='producer_dashboard'),
    path('producer/assess/<int:inventory_id>/', views.assess_quality, name='assess_quality'),
    path('product/<int:product_id>/forecast/', views.demand_forecast, name='demand_forecast'),
    
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('api/model-performance/', views.model_performance, name='model_performance'),
    
    path('api/frequent-orders/', views.frequent_orders, name='frequent_orders'),
]
