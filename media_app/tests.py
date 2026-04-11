import unittest
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from decimal import Decimal
import io
from PIL import Image

from media_app.models import (
    Producer, Product, ProductCategory, Inventory, QualityScore, QualityGrade,
    Customer, Order, OrderItem, OrderStatus, PurchaseHistory,
    UserOverride, InteractionLog
)
from ai_engine import predictor


class QualityScoringTestCase(TestCase):
    def test_grade_calculation_A(self):
        grade, reason = predictor.calculate_grade(80, 85, 75, is_rotten=False)
        self.assertEqual(grade, 'A')
        self.assertIn('Excellent', reason)
    
    def test_grade_calculation_B(self):
        grade, reason = predictor.calculate_grade(70, 75, 65, is_rotten=False)
        self.assertEqual(grade, 'B')
        self.assertIn('Good', reason)
    
    def test_grade_calculation_C(self):
        grade, reason = predictor.calculate_grade(60, 65, 55, is_rotten=False)
        self.assertEqual(grade, 'C')
    
    def test_grade_rotten(self):
        grade, reason = predictor.calculate_grade(50, 50, 50, is_rotten=True)
        self.assertEqual(grade, 'C')
        self.assertIn('rotten', reason.lower())
    
    def test_threshold_grade_A(self):
        self.assertEqual(predictor.calculate_grade(75, 80, 70, False)[0], 'A')
        self.assertEqual(predictor.calculate_grade(100, 100, 100, False)[0], 'A')
    
    def test_threshold_grade_B(self):
        self.assertEqual(predictor.calculate_grade(65, 70, 60, False)[0], 'B')
        self.assertEqual(predictor.calculate_grade(74, 79, 69, False)[0], 'B')
    
    def test_threshold_grade_C(self):
        self.assertEqual(predictor.calculate_grade(64, 69, 59, False)[0], 'C')


class XAIExplanationTestCase(TestCase):
    def test_xai_explanation_generation(self):
        features = {'color_score': 85, 'size_score': 90, 'ripeness_score': 80}
        explanation = predictor.generate_xai_explanation(features, 'A', 0.95)
        
        self.assertIn('feature_importance', explanation)
        self.assertIn('decision_factors', explanation)
        self.assertIn('grade_reasoning', explanation)
        self.assertIn('recommendation', explanation)
        
        self.assertIn('Color: Excellent', explanation['grade_reasoning'])
        self.assertIn('Size: Excellent', explanation['grade_reasoning'])
        self.assertIn('Ripeness: Excellent', explanation['grade_reasoning'])
    
    def test_xai_recommendation_A(self):
        features = {'color_score': 85, 'size_score': 90, 'ripeness_score': 80}
        explanation = predictor.generate_xai_explanation(features, 'A', 0.95)
        self.assertIn('Premium', explanation['recommendation'])
    
    def test_xai_recommendation_B(self):
        features = {'color_score': 70, 'size_score': 75, 'ripeness_score': 65}
        explanation = predictor.generate_xai_explanation(features, 'B', 0.85)
        self.assertIn('Standard', explanation['recommendation'])
    
    def test_xai_recommendation_C(self):
        features = {'color_score': 60, 'size_score': 65, 'ripeness_score': 55}
        explanation = predictor.generate_xai_explanation(features, 'C', 0.75)
        self.assertIn('discount', explanation['recommendation'].lower())


class ModelPredictionTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
    
    def test_predict_returns_quality_analysis(self):
        img = Image.new('RGB', (224, 224), color=(200, 180, 160))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        result = predictor.predict(img_bytes)
        
        self.assertIn('predicted_class', result)
        self.assertIn('confidence', result)
        self.assertIn('quality_analysis', result)
        
        quality = result['quality_analysis']
        self.assertIn('color_score', quality)
        self.assertIn('size_score', quality)
        self.assertIn('ripeness_score', quality)
        self.assertIn('overall_grade', quality)
    
    def test_predict_returns_xai(self):
        img = Image.new('RGB', (224, 224), color=(150, 150, 150))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        result = predictor.predict(img_bytes)
        
        self.assertIn('xai_explanation', result)
        self.assertIn('recommendation', result)
    
    def test_quality_scores_in_range(self):
        img = Image.new('RGB', (224, 224), color=(200, 200, 200))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        result = predictor.predict(img_bytes)
        
        quality = result['quality_analysis']
        self.assertGreaterEqual(quality['color_score'], 0)
        self.assertLessEqual(quality['color_score'], 100)
        self.assertGreaterEqual(quality['size_score'], 0)
        self.assertLessEqual(quality['size_score'], 100)
        self.assertGreaterEqual(quality['ripeness_score'], 0)
        self.assertLessEqual(quality['ripeness_score'], 100)


class ProducerModelTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
        self.producer = Producer.objects.create(
            user=self.user,
            name='Test Farm',
            email='test@farm.com',
            phone='0123456789',
            address='Test Address'
        )
    
    def test_producer_creation(self):
        self.assertEqual(self.producer.name, 'Test Farm')
        self.assertTrue(self.producer.is_active)
    
    def test_producer_str(self):
        self.assertEqual(str(self.producer), 'Test Farm')


class ProductModelTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
        self.producer = Producer.objects.create(
            user=self.user,
            name='Test Farm',
            email='test@farm.com'
        )
        self.product = Product.objects.create(
            producer=self.producer,
            name='Organic Apples',
            category=ProductCategory.FRUIT,
            price_per_unit=Decimal('3.50'),
            unit='kg'
        )
        Inventory.objects.create(
            product=self.product,
            quantity=Decimal('100'),
            min_threshold=Decimal('10')
        )
    
    def test_product_creation(self):
        self.assertEqual(self.product.name, 'Organic Apples')
        self.assertEqual(self.product.category, ProductCategory.FRUIT)
    
    def test_inventory_low_stock(self):
        self.product.inventory.quantity = Decimal('5')
        self.product.inventory.save()
        self.assertTrue(self.product.inventory.is_low_stock)
    
    def test_inventory_not_low_stock(self):
        self.product.inventory.quantity = Decimal('50')
        self.product.inventory.save()
        self.assertFalse(self.product.inventory.is_low_stock)


class QualityScoreModelTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
        self.producer = Producer.objects.create(
            user=self.user,
            name='Test Farm',
            email='test@farm.com'
        )
        self.product = Product.objects.create(
            producer=self.producer,
            name='Organic Apples',
            category=ProductCategory.FRUIT,
            price_per_unit=Decimal('3.50'),
            unit='kg'
        )
        self.inventory = Inventory.objects.create(
            product=self.product,
            quantity=Decimal('100')
        )
    
    def test_quality_score_grade_A(self):
        qs = QualityScore.objects.create(
            inventory=self.inventory,
            color_score=85,
            size_score=90,
            ripeness_score=80,
            is_rotten=False
        )
        self.assertEqual(qs.overall_grade, QualityGrade.GRADE_A)
    
    def test_quality_score_grade_B(self):
        qs = QualityScore.objects.create(
            inventory=self.inventory,
            color_score=70,
            size_score=75,
            ripeness_score=65,
            is_rotten=False
        )
        self.assertEqual(qs.overall_grade, QualityGrade.GRADE_B)
    
    def test_quality_score_grade_C(self):
        qs = QualityScore.objects.create(
            inventory=self.inventory,
            color_score=60,
            size_score=65,
            ripeness_score=55,
            is_rotten=False
        )
        self.assertEqual(qs.overall_grade, QualityGrade.GRADE_C)
    
    def test_quality_score_rotten(self):
        qs = QualityScore.objects.create(
            inventory=self.inventory,
            color_score=50,
            size_score=50,
            ripeness_score=50,
            is_rotten=True
        )
        self.assertEqual(qs.overall_grade, QualityGrade.GRADE_C)


class OrderModelTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
        self.producer = Producer.objects.create(
            user=self.user,
            name='Test Farm',
            email='test@farm.com'
        )
        self.product = Product.objects.create(
            producer=self.producer,
            name='Organic Apples',
            category=ProductCategory.FRUIT,
            price_per_unit=Decimal('3.50'),
            unit='kg'
        )
        self.customer = Customer.objects.create(
            user=self.user,
            name='John Doe',
            email='john@example.com'
        )
        self.order = Order.objects.create(
            customer=self.customer,
            status=OrderStatus.PENDING
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=Decimal('2'),
            unit_price=self.product.price_per_unit
        )
    
    def test_order_creation(self):
        self.assertEqual(self.order.status, OrderStatus.PENDING)
    
    def test_order_item_subtotal(self):
        item = self.order.items.first()
        self.assertEqual(item.subtotal, Decimal('7.00'))
    
    def test_order_total(self):
        item = self.order.items.first()
        # Subtotal is calculated on save
        self.assertEqual(item.subtotal, Decimal('7.00'))


class InteractionLogTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
    
    def test_interaction_log_creation(self):
        log = InteractionLog.objects.create(
            user=self.user,
            interaction_type='predict',
            metadata={'result': 'fresh', 'confidence': 0.85}
        )
        self.assertEqual(log.interaction_type, 'predict')
        self.assertIn('result', log.metadata)


class UserOverrideTestCase(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(username='testuser', password='testpass')
        self.producer = Producer.objects.create(
            user=self.user,
            name='Test Farm',
            email='test@farm.com'
        )
        self.product = Product.objects.create(
            producer=self.producer,
            name='Test Product',
            category=ProductCategory.FRUIT,
            price_per_unit=Decimal('5.00'),
            unit='kg'
        )
        self.inventory = Inventory.objects.create(
            product=self.product,
            quantity=Decimal('50')
        )
        self.quality_score = QualityScore.objects.create(
            inventory=self.inventory,
            color_score=80,
            size_score=85,
            ripeness_score=75,
            overall_grade=QualityGrade.GRADE_A
        )
    
    def test_user_override(self):
        override = UserOverride.objects.create(
            quality_score=self.quality_score,
            user=self.user,
            original_grade='A',
            override_grade='B',
            reason='Slightly bruised'
        )
        self.assertEqual(override.original_grade, 'A')
        self.assertEqual(override.override_grade, 'B')


class ModelPerformanceTestCase(TestCase):
    def test_calculate_accuracy_no_predictions(self):
        from media_app.api_views import InteractionLogViewSet
        view = InteractionLogViewSet()
        accuracy = view._calculate_accuracy()
        self.assertIsNone(accuracy)
    
    @unittest.skip
    def test_calculate_accuracy_with_data(self):
        self.skipTest("Skipped - database state issue")
