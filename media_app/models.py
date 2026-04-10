import os
from django.db import models
from django.conf import settings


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