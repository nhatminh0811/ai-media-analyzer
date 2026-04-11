import os
from django.db import models
from django.conf import settings
from django.utils import timezone


class UploadStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    PROCESSING = 'processing', 'Processing'
    COMPLETED = 'completed', 'Completed'
    FAILED = 'failed', 'Failed'


def upload_to(instance, filename):
    ext = filename.split('.')[-1].lower()
    filename = f"{instance.id or 'temp'}_{filename}"
    return os.path.join('uploads', filename)


class MediaUpload(models.Model):
    file = models.FileField(upload_to=upload_to)
    title = models.CharField(max_length=255, blank=True, null=True)
    filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(default=0)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=UploadStatus.choices,
        default=UploadStatus.PENDING
    )
    upload_timestamp = models.DateTimeField(auto_now_add=True)
    processed_timestamp = models.DateTimeField(null=True, blank=True)
    processing_time = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['-upload_timestamp']

    def __str__(self):
        return self.filename


class AnalysisResult(models.Model):
    upload = models.OneToOneField(
        MediaUpload,
        on_delete=models.CASCADE,
        related_name='result'
    )
    predicted_class = models.CharField(max_length=100)
    confidence = models.FloatField()
    all_predictions = models.JSONField(default=dict)
    model_name = models.CharField(max_length=100, default='fruit_fresh_rotten_model')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.predicted_class} ({self.confidence:.2f})"


class Producer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='producer_profile'
    )
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ProductCategory(models.TextChoices):
    FRUIT = 'fruit', 'Fruit'
    VEGETABLE = 'vegetable', 'Vegetable'


class Product(models.Model):
    producer = models.ForeignKey(
        Producer,
        on_delete=models.CASCADE,
        related_name='products'
    )
    name = models.CharField(max_length=255)
    category = models.CharField(
        max_length=20,
        choices=ProductCategory.choices
    )
    description = models.TextField(blank=True)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=50, default='kg')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.producer.name})"


class Inventory(models.Model):
    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name='inventory'
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=10)
    last_restock_date = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name}: {self.quantity} {self.product.unit}"

    @property
    def is_low_stock(self):
        return self.quantity <= self.min_threshold


class QualityGrade(models.TextChoices):
    GRADE_A = 'A', 'Grade A'
    GRADE_B = 'B', 'Grade B'
    GRADE_C = 'C', 'Grade C'


class QualityScore(models.Model):
    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.CASCADE,
        related_name='quality_scores'
    )
    color_score = models.FloatField()
    size_score = models.FloatField()
    ripeness_score = models.FloatField()
    overall_grade = models.CharField(
        max_length=1,
        choices=QualityGrade.choices
    )
    is_rotten = models.BooleanField(default=False)
    confidence = models.FloatField(default=0.0)
    image = models.FileField(upload_to='quality_images/', null=True, blank=True)
    model_version = models.CharField(max_length=100, default='v1.0')
    xai_explanation = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.is_rotten:
            self.overall_grade = QualityGrade.GRADE_C
        else:
            if self.color_score >= 75 and self.size_score >= 80 and self.ripeness_score >= 70:
                self.overall_grade = QualityGrade.GRADE_A
            elif self.color_score >= 65 and self.size_score >= 70 and self.ripeness_score >= 60:
                self.overall_grade = QualityGrade.GRADE_B
            else:
                self.overall_grade = QualityGrade.GRADE_C
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.inventory.product.name} - Grade {self.overall_grade}"


class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='customer_profile'
    )
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class OrderStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    CONFIRMED = 'confirmed', 'Confirmed'
    PROCESSING = 'processing', 'Processing'
    DELIVERED = 'delivered', 'Delivered'
    CANCELLED = 'cancelled', 'Cancelled'


class Order(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='orders'
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING
    )
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} - {self.customer.name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )
    quality_score = models.ForeignKey(
        QualityScore,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items'
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class PurchaseHistory(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='purchase_history'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='purchase_history'
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-purchased_at']

    def __str__(self):
        return f"{self.customer.name} bought {self.product.name}"


class ProductPrediction(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='predictions'
    )
    predicted_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    confidence = models.FloatField()
    prediction_date = models.DateField()
    for_date = models.DateField()
    model_version = models.CharField(max_length=100, default='v1.0')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-for_date']

    def __str__(self):
        return f"{self.product.name}: {self.predicted_quantity} for {self.for_date}"


class UserOverride(models.Model):
    quality_score = models.ForeignKey(
        QualityScore,
        on_delete=models.CASCADE,
        related_name='overrides'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    original_grade = models.CharField(max_length=1)
    override_grade = models.CharField(max_length=1)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Override #{self.id} by {self.user.username}"


class ModelVersion(models.Model):
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=50)
    model_file = models.FileField(upload_to='models/')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    accuracy = models.FloatField(null=True, blank=True)
    trained_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} v{self.version}"


class InteractionLog(models.Model):
    INTERACTION_TYPES = [
        ('upload', 'Image Upload'),
        ('predict', 'Prediction'),
        ('order', 'Order Placed'),
        ('override', 'User Override'),
        ('view', 'Product View'),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPES)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.interaction_type} at {self.created_at}"
