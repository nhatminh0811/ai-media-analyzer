from rest_framework import serializers
from .models import (
    MediaUpload, AnalysisResult, UploadStatus,
    Producer, Product, ProductCategory, Inventory, QualityScore, QualityGrade,
    Customer, Order, OrderItem, OrderStatus, PurchaseHistory,
    ProductPrediction, UserOverride, ModelVersion, InteractionLog
)


class AnalysisResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalysisResult
        fields = ['id', 'predicted_class', 'confidence', 'all_predictions', 'model_name', 'created_at']


class MediaUploadSerializer(serializers.ModelSerializer):
    result = AnalysisResultSerializer(read_only=True)
    
    class Meta:
        model = MediaUpload
        fields = ['id', 'file', 'filename', 'title', 'file_size', 'width', 'height',
                  'status', 'upload_timestamp', 'processed_timestamp', 'processing_time', 'result']
        read_only_fields = ['id', 'upload_timestamp', 'processed_timestamp', 'processing_time']


class MediaUploadCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaUpload
        fields = ['file', 'title']


class ProducerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producer
        fields = ['id', 'name', 'email', 'phone', 'address', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductSerializer(serializers.ModelSerializer):
    inventory_quantity = serializers.DecimalField(
        source='inventory.quantity', max_digits=10, decimal_places=2, read_only=True
    )
    is_low_stock = serializers.BooleanField(source='inventory.is_low_stock', read_only=True)
    
    class Meta:
        model = Product
        fields = ['id', 'producer', 'name', 'category', 'description', 'price_per_unit', 'unit',
                  'is_active', 'inventory_quantity', 'is_low_stock', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['name', 'category', 'description', 'price_per_unit', 'unit']


class InventorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    producer_name = serializers.CharField(source='product.producer.name', read_only=True)
    
    class Meta:
        model = Inventory
        fields = ['id', 'product', 'product_name', 'producer_name', 'quantity', 'min_threshold',
                  'last_restock_date', 'is_low_stock', 'updated_at']
        read_only_fields = ['id', 'is_low_stock', 'updated_at']


class QualityScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = QualityScore
        fields = ['id', 'inventory', 'color_score', 'size_score', 'ripeness_score',
                  'overall_grade', 'is_rotten', 'confidence', 'image', 'model_version',
                  'xai_explanation', 'created_at']
        read_only_fields = ['id', 'created_at']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'user', 'name', 'email', 'phone', 'address', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    grade = serializers.CharField(source='quality_score.overall_grade', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'quality_score', 'grade', 'quantity', 'unit_price', 'subtotal']
        read_only_fields = ['id', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'customer', 'customer_name', 'status', 'total_amount', 'notes', 'items', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class OrderCreateSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    
    class Meta:
        model = Order
        fields = ['customer', 'status', 'notes', 'items']
    
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        order = Order.objects.create(**validated_data)
        
        total = 0
        for item_data in items_data:
            product = item_data['product']
            quantity = item_data['quantity']
            unit_price = product.price_per_unit
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=unit_price
            )
            total += float(quantity) * float(unit_price)
        
        order.total_amount = total
        order.save()
        
        return order


class PurchaseHistorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    
    class Meta:
        model = PurchaseHistory
        fields = ['id', 'customer', 'customer_name', 'product', 'product_name', 'quantity',
                  'price_at_purchase', 'purchased_at']
        read_only_fields = ['id', 'purchased_at']


class ProductPredictionSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = ProductPrediction
        fields = ['id', 'product', 'product_name', 'predicted_quantity', 'confidence',
                  'prediction_date', 'for_date', 'model_version', 'created_at']
        read_only_fields = ['id', 'created_at']


class UserOverrideSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    product_name = serializers.CharField(source='quality_score.inventory.product.name', read_only=True)
    
    class Meta:
        model = UserOverride
        fields = ['id', 'quality_score', 'product_name', 'user', 'user_name',
                  'original_grade', 'override_grade', 'reason', 'created_at']
        read_only_fields = ['id', 'created_at']


class ModelVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelVersion
        fields = ['id', 'name', 'version', 'model_file', 'description', 'is_active',
                  'accuracy', 'trained_at', 'created_at']
        read_only_fields = ['id', 'created_at']


class InteractionLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = InteractionLog
        fields = ['id', 'user', 'user_name', 'interaction_type', 'metadata', 'created_at']
        read_only_fields = ['id', 'created_at']


class FrequentItemSerializer(serializers.Serializer):
    product__id = serializers.IntegerField()
    product__name = serializers.CharField()
    total_quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    order_count = serializers.IntegerField()


class DemandPredictionSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    product_name = serializers.CharField(allow_null=True)
    predicted_quantity = serializers.DecimalField(max_digits=10, decimal_places=2)
    confidence = serializers.FloatField()
    for_date = serializers.CharField()
    trend = serializers.CharField()
    historical_avg = serializers.FloatField(allow_null=True)
    data_points = serializers.IntegerField(allow_null=True)
