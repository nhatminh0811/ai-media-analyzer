from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils import timezone
from django.db.models import Q
from PIL import Image
import time

from .models import MediaUpload, AnalysisResult, UploadStatus
from .serializers import MediaUploadSerializer, MediaUploadCreateSerializer
from ai_engine import predict


class MediaUploadViewSet(viewsets.ModelViewSet):
    queryset = MediaUpload.objects.all()
    serializer_class = MediaUploadSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'create':
            return MediaUploadCreateSerializer
        return MediaUploadSerializer

    def get_queryset(self):
        queryset = MediaUpload.objects.all()
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by('-upload_timestamp')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        upload = serializer.save()
        upload.filename = upload.file.name
        upload.file_size = upload.file.size
        
        try:
            img = Image.open(upload.file)
            upload.width, upload.height = img.size
            upload.file.seek(0)
        except:
            pass
        
        upload.status = UploadStatus.PENDING
        upload.save()
        
        headers = self.get_success_headers(serializer.data)
        return Response(
            {'id': upload.id, 'status': 'pending', 'message': 'File uploaded successfully'},
            status=status.HTTP_201_CREATED, headers=headers
        )

    @action(detail=True, methods=['post'])
    def analyze(self, request, pk=None):
        upload = self.get_object()
        
        if upload.status == UploadStatus.COMPLETED:
            return Response({
                'message': 'Already analyzed',
                'result': MediaUploadSerializer(upload).data.get('result')
            })
        
        upload.status = UploadStatus.PROCESSING
        upload.save()
        
        start_time = time.time()
        
        try:
            result = predict(upload.file)
            upload.file.seek(0)
            
            AnalysisResult.objects.update_or_create(
                upload=upload,
                defaults={
                    'predicted_class': result.get('predicted_class', 'unknown'),
                    'confidence': result.get('confidence', 0.0),
                    'all_predictions': result.get('all_predictions', {})
                }
            )
            
            upload.status = UploadStatus.COMPLETED
            upload.processing_time = time.time() - start_time
            upload.processed_timestamp = timezone.now()
            upload.save()
            
            return Response({
                'status': 'completed',
                'result': result
            })
        except Exception as e:
            upload.status = UploadStatus.FAILED
            upload.save()
            return Response(
                {'status': 'failed', 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def result(self, request, pk=None):
        upload = self.get_object()
        try:
            result = upload.result
            from .serializers import AnalysisResultSerializer
            return Response(AnalysisResultSerializer(result).data)
        except AnalysisResult.DoesNotExist:
            return Response(
                {'detail': 'No result available'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.file:
            try:
                instance.file.delete()
            except:
                pass
        return super().destroy(request, *args, **kwargs)


class AnalyzeViewSet(viewsets.GenericViewSet):
    queryset = MediaUpload.objects.all()
    serializer_class = MediaUploadCreateSerializer
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        upload = serializer.save()
        upload.filename = upload.file.name
        upload.file_size = upload.file.size
        
        try:
            img = Image.open(upload.file)
            upload.width, upload.height = img.size
            upload.file.seek(0)
        except:
            pass
        
        upload.status = UploadStatus.PROCESSING
        upload.save()
        
        start_time = time.time()
        
        try:
            result = predict(upload.file)
            upload.file.seek(0)
            
            AnalysisResult.objects.create(
                upload=upload,
                predicted_class=result.get('predicted_class', 'unknown'),
                confidence=result.get('confidence', 0.0),
                all_predictions=result.get('all_predictions', {})
            )
            
            upload.status = UploadStatus.COMPLETED
            upload.processing_time = time.time() - start_time
            upload.processed_timestamp = timezone.now()
            upload.save()
            
            from .serializers import MediaUploadSerializer
            return Response(
                MediaUploadSerializer(upload).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            upload.status = UploadStatus.FAILED
            upload.save()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )