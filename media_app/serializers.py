from rest_framework import serializers
from .models import MediaUpload, AnalysisResult, UploadStatus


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