from django.contrib import admin
from .models import (
    MediaUpload, AnalysisResult,
    Producer, Product, Inventory, QualityScore,
    Customer, Order, OrderItem, PurchaseHistory,
    ProductPrediction, UserOverride, ModelVersion, InteractionLog
)


@admin.register(MediaUpload)
class MediaUploadAdmin(admin.ModelAdmin):
    list_display = ['filename', 'status', 'upload_timestamp', 'processed_timestamp']
    list_filter = ['status']


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ['upload', 'predicted_class', 'confidence', 'created_at']


@admin.register(Producer)
class ProducerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'is_active', 'created_at']
    list_filter = ['is_active']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'producer', 'category', 'price_per_unit', 'is_active']
    list_filter = ['category', 'is_active']


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ['product', 'quantity', 'min_threshold', 'updated_at']
    list_filter = []


@admin.register(QualityScore)
class QualityScoreAdmin(admin.ModelAdmin):
    list_display = ['inventory', 'color_score', 'size_score', 'ripeness_score', 'overall_grade', 'created_at']
    list_filter = ['overall_grade']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'is_active', 'created_at']
    list_filter = ['is_active']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'status', 'total_amount', 'created_at']
    list_filter = ['status']
    inlines = [OrderItemInline]


@admin.register(PurchaseHistory)
class PurchaseHistoryAdmin(admin.ModelAdmin):
    list_display = ['customer', 'product', 'quantity', 'purchased_at']
    list_filter = ['purchased_at']


@admin.register(ProductPrediction)
class ProductPredictionAdmin(admin.ModelAdmin):
    list_display = ['product', 'predicted_quantity', 'for_date', 'confidence']


@admin.register(UserOverride)
class UserOverrideAdmin(admin.ModelAdmin):
    list_display = ['quality_score', 'user', 'original_grade', 'override_grade', 'created_at']


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ['name', 'version', 'is_active', 'accuracy', 'created_at']
    list_filter = ['is_active']


@admin.register(InteractionLog)
class InteractionLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'interaction_type', 'created_at']
    list_filter = ['interaction_type']
