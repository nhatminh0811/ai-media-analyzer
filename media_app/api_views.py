from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.utils import timezone
from django.db.models import Q, Sum, Count, F
from django.db import models
from PIL import Image
import time
import logging

from .models import (
    MediaUpload, AnalysisResult, UploadStatus,
    Producer, Product, Inventory, QualityScore, QualityGrade,
    Customer, Order, OrderItem, OrderStatus, PurchaseHistory,
    ProductPrediction, UserOverride, ModelVersion, InteractionLog
)
from .serializers import (
    MediaUploadSerializer, MediaUploadCreateSerializer,
    ProducerSerializer, ProductSerializer, ProductCreateSerializer,
    InventorySerializer, QualityScoreSerializer,
    CustomerSerializer, OrderSerializer, OrderCreateSerializer,
    PurchaseHistorySerializer, ProductPredictionSerializer,
    UserOverrideSerializer, ModelVersionSerializer, InteractionLogSerializer,
    FrequentItemSerializer, DemandPredictionSerializer
)
from ai_engine import predict

logger = logging.getLogger(__name__)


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
        
        InteractionLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            interaction_type='upload',
            metadata={'file': upload.filename, 'size': upload.file_size}
        )
        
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
            
            InteractionLog.objects.create(
                user=request.user if request.user.is_authenticated else None,
                interaction_type='predict',
                metadata={
                    'upload_id': upload.id,
                    'result': result.get('predicted_class'),
                    'confidence': result.get('confidence'),
                    'quality': result.get('quality_analysis')
                }
            )
            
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


class ProducerViewSet(viewsets.ModelViewSet):
    queryset = Producer.objects.all()
    serializer_class = ProducerSerializer

    def get_queryset(self):
        queryset = Producer.objects.all()
        active = self.request.query_params.get('is_active')
        if active is not None:
            queryset = queryset.filter(is_active=active.lower() == 'true')
        return queryset


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.select_related('producer', 'inventory').all()
        category = self.request.query_params.get('category')
        producer_id = self.request.query_params.get('producer_id')
        is_active = self.request.query_params.get('is_active')
        
        if category:
            queryset = queryset.filter(category=category)
        if producer_id:
            queryset = queryset.filter(producer_id=producer_id)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset

    @action(detail=True, methods=['get'])
    def demand_prediction(self, request, pk=None):
        product = self.get_object()
        days_ahead = int(request.query_params.get('days_ahead', 7))
        
        result = predict.predict_demand(product.id, days_ahead)
        
        if result:
            serializer = DemandPredictionSerializer(result)
            return Response(serializer.data)
        return Response(
            {'detail': 'Unable to generate prediction'},
            status=status.HTTP_404_NOT_FOUND
        )

    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        low_stock_products = Inventory.objects.filter(
            quantity__lte=models.F('min_threshold')
        ).select_related('product', 'product__producer')
        
        serializer = InventorySerializer(low_stock_products, many=True)
        return Response(serializer.data)


class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer

    def get_queryset(self):
        queryset = Inventory.objects.select_related('product', 'product__producer').all()
        low_stock = self.request.query_params.get('low_stock')
        if low_stock and low_stock.lower() == 'true':
            queryset = queryset.filter(quantity__lte=models.F('min_threshold'))
        return queryset

    @action(detail=True, methods=['post'])
    def assess_quality(self, request, pk=None):
        inventory = self.get_object()
        
        upload_id = request.data.get('upload_id')
        if not upload_id:
            return Response(
                {'error': 'upload_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            upload = MediaUpload.objects.get(id=upload_id)
            result = predict(upload.file)
            upload.file.seek(0)
            
            quality = result.get('quality_analysis', {})
            xai = result.get('xai_explanation', {})
            
            quality_score = QualityScore.objects.create(
                inventory=inventory,
                color_score=quality.get('color_score', 0),
                size_score=quality.get('size_score', 0),
                ripeness_score=quality.get('ripeness_score', 0),
                overall_grade=quality.get('overall_grade', 'C'),
                is_rotten=quality.get('is_rotten', False),
                confidence=result.get('confidence', 0),
                image=upload.file,
                model_version='v1.0',
                xai_explanation=xai
            )
            
            return Response(QualityScoreSerializer(quality_score).data)
        except MediaUpload.DoesNotExist:
            return Response(
                {'error': 'Upload not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

    @action(detail=True, methods=['get'])
    def purchase_history(self, request, pk=None):
        customer = self.get_object()
        history = PurchaseHistory.objects.filter(customer=customer).select_related('product')[:50]
        serializer = PurchaseHistorySerializer(history, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def frequent_orders(self, request, pk=None):
        customer = self.get_object()
        frequent_items = predict.get_frequently_ordered_items(customer.id)
        serializer = FrequentItemSerializer(frequent_items, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def quick_reorder(self, request, pk=None):
        customer = self.get_object()
        product_ids = request.data.get('product_ids', [])
        quantities = request.data.get('quantities', [])
        
        if not product_ids:
            return Response(
                {'error': 'product_ids required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order = Order.objects.create(
            customer=customer,
            status=OrderStatus.PENDING
        )
        
        total = 0
        for i, product_id in enumerate(product_ids):
            product = Product.objects.get(id=product_id)
            qty = quantities[i] if i < len(quantities) else 1
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=qty,
                unit_price=product.price_per_unit
            )
            total += float(qty) * float(product.price_per_unit)
        
        order.total_amount = total
        order.save()
        
        InteractionLog.objects.create(
            user=request.user,
            interaction_type='order',
            metadata={'order_id': order.id, 'products': product_ids}
        )
        
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    def get_queryset(self):
        queryset = Order.objects.select_related('customer').prefetch_related('items__product').all()
        status_filter = self.request.query_params.get('status')
        customer_id = self.request.query_params.get('customer_id')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        
        InteractionLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            interaction_type='order',
            metadata={'order_id': order.id, 'total': str(order.total_amount)}
        )
        
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class PurchaseHistoryViewSet(viewsets.ModelViewSet):
    queryset = PurchaseHistory.objects.all()
    serializer_class = PurchaseHistorySerializer

    def get_queryset(self):
        queryset = PurchaseHistory.objects.select_related('customer', 'product').all()
        customer_id = self.request.query_params.get('customer_id')
        product_id = self.request.query_params.get('product_id')
        
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        
        return queryset.order_by('-purchased_at')


class ProductPredictionViewSet(viewsets.ModelViewSet):
    queryset = ProductPrediction.objects.all()
    serializer_class = ProductPredictionSerializer

    @action(detail=False, methods=['post'])
    def generate_prediction(self, request):
        product_id = request.data.get('product_id')
        days_ahead = int(request.data.get('days_ahead', 7))
        
        if not product_id:
            return Response(
                {'error': 'product_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result = predict.predict_demand(product_id, days_ahead)
        
        if result:
            prediction = ProductPrediction.objects.create(
                product_id=product_id,
                predicted_quantity=result['predicted_quantity'],
                confidence=result['confidence'],
                prediction_date=timezone.now().date(),
                for_date=result['for_date'],
                model_version='v1.0'
            )
            return Response(ProductPredictionSerializer(prediction).data)
        
        return Response(
            {'error': 'Unable to generate prediction'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


class UserOverrideViewSet(viewsets.ModelViewSet):
    queryset = UserOverride.objects.all()
    serializer_class = UserOverrideSerializer

    def create(self, request, *args, **kwargs):
        quality_score_id = request.data.get('quality_score_id')
        override_grade = request.data.get('override_grade')
        reason = request.data.get('reason')
        
        if not all([quality_score_id, override_grade, reason]):
            return Response(
                {'error': 'quality_score_id, override_grade, and reason required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            quality_score = QualityScore.objects.get(id=quality_score_id)
        except QualityScore.DoesNotExist:
            return Response(
                {'error': 'Quality score not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        override = UserOverride.objects.create(
            quality_score=quality_score,
            user=request.user,
            original_grade=quality_score.overall_grade,
            override_grade=override_grade,
            reason=reason
        )
        
        quality_score.overall_grade = override_grade
        quality_score.save()
        
        InteractionLog.objects.create(
            user=request.user,
            interaction_type='override',
            metadata={
                'quality_score_id': quality_score_id,
                'original': quality_score.overall_grade,
                'override': override_grade,
                'reason': reason
            }
        )
        
        return Response(UserOverrideSerializer(override).data, status=status.HTTP_201_CREATED)


class ModelVersionViewSet(viewsets.ModelViewSet):
    queryset = ModelVersion.objects.all()
    serializer_class = ModelVersionSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        model_version = self.get_object()
        
        ModelVersion.objects.filter(is_active=True).update(is_active=False)
        
        model_version.is_active = True
        model_version.save()
        
        return Response(ModelVersionSerializer(model_version).data)

    @action(detail=False, methods=['get'])
    def active(self, request):
        active_model = ModelVersion.objects.filter(is_active=True).first()
        if active_model:
            return Response(ModelVersionSerializer(active_model).data)
        return Response(
            {'detail': 'No active model'},
            status=status.HTTP_404_NOT_FOUND
        )


class InteractionLogViewSet(viewsets.ModelViewSet):
    queryset = InteractionLog.objects.all()
    serializer_class = InteractionLogSerializer

    def get_queryset(self):
        queryset = InteractionLog.objects.all()
        interaction_type = self.request.query_params.get('type')
        user_id = self.request.query_params.get('user_id')
        
        if interaction_type:
            queryset = queryset.filter(interaction_type=interaction_type)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        return queryset[:1000]

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        total_uploads = InteractionLog.objects.filter(interaction_type='upload').count()
        total_predictions = InteractionLog.objects.filter(interaction_type='predict').count()
        total_orders = InteractionLog.objects.filter(interaction_type='order').count()
        total_overrides = InteractionLog.objects.filter(interaction_type='override').count()
        
        return Response({
            'total_uploads': total_uploads,
            'total_predictions': total_predictions,
            'total_orders': total_orders,
            'total_overrides': total_overrides,
            'model_accuracy': self._calculate_accuracy()
        })
    
    def _calculate_accuracy(self):
        overrides = UserOverride.objects.count()
        total_predictions = InteractionLog.objects.filter(interaction_type='predict').count()
        
        if total_predictions == 0:
            return None
        
        accuracy = ((total_predictions - overrides) / total_predictions) * 100
        return round(accuracy, 2)


class AdminDashboardViewSet(viewsets.GenericViewSet):
    queryset = InteractionLog.objects.none()
    serializer_class = InteractionLogSerializer

    @action(detail=False, methods=['get'])
    def overview(self, request):
        from django.db import models as django_models
        
        total_producers = Producer.objects.filter(is_active=True).count()
        total_products = Product.objects.filter(is_active=True).count()
        total_customers = Customer.objects.filter(is_active=True).count()
        total_orders = Order.objects.count()
        pending_orders = Order.objects.filter(status=OrderStatus.PENDING).count()
        low_stock_items = Inventory.objects.filter(
            quantity__lte=django_models.F('min_threshold')
        ).count()
        
        recent_interactions = InteractionLog.objects.all()[:10]
        recent_orders = Order.objects.all()[:5]
        
        return Response({
            'statistics': {
                'total_producers': total_producers,
                'total_products': total_products,
                'total_customers': total_customers,
                'total_orders': total_orders,
                'pending_orders': pending_orders,
                'low_stock_items': low_stock_items
            },
            'recent_interactions': InteractionLogSerializer(recent_interactions, many=True).data,
            'recent_orders': OrderSerializer(recent_orders, many=True).data
        })

    @action(detail=False, methods=['get'])
    def model_performance(self, request):
        total_predictions = InteractionLog.objects.filter(interaction_type='predict').count()
        total_overrides = InteractionLog.objects.filter(interaction_type='override').count()
        
        if total_predictions == 0:
            accuracy = None
        else:
            accuracy = ((total_predictions - total_overrides) / total_predictions) * 100
        
        grade_distribution = QualityScore.objects.values('overall_grade').annotate(
            count=django_models.Count('id')
        )
        
        return Response({
            'total_predictions': total_predictions,
            'total_overrides': total_overrides,
            'accuracy': round(accuracy, 2) if accuracy else None,
            'grade_distribution': list(grade_distribution)
        })
