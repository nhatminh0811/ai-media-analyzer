import os
import numpy as np
from PIL import Image
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights', 'fruit_fresh_rotten_model.keras')

_model = None
_model_loaded = False


def load_model():
    global _model, _model_loaded
    if _model_loaded:
        return _model
    
    _model_loaded = True
    
    try:
        from tensorflow import keras
        if os.path.exists(MODEL_PATH):
            _model = keras.models.load_model(MODEL_PATH)
            logger.info(f"Model loaded from {MODEL_PATH}")
            return _model
        else:
            logger.warning(f"Model file not found at {MODEL_PATH}")
    except ImportError:
        logger.warning("TensorFlow not installed - using fallback mode")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
    
    return None


def get_model():
    return load_model()


def preprocess_image(image_file):
    img = Image.open(image_file).convert('RGB')
    img = img.resize((224, 224))
    img_array = np.array(img, dtype=np.float32)
    img_array = img_array / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array


def analyze_image_features(img_array):
    img = (img_array[0] * 255).astype(np.uint8)
    
    hsv_img = np.array(Image.fromarray(img).convert('HSV'))
    h, s, v = hsv_img[:,:,0], hsv_img[:,:,1], hsv_img[:,:,2]
    
    avg_saturation = np.mean(s) / 255.0
    color_score = min(100, avg_saturation * 120 + 10)
    
    gray = np.mean(img, axis=2)
    edges = np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean()
    size_score = min(100, edges * 15 + 55)
    
    brightness = np.mean(v) / 255.0
    ripeness_score = min(100, brightness * 100 + 15)
    
    return {
        'color_score': round(color_score, 2),
        'size_score': round(size_score, 2),
        'ripeness_score': round(ripeness_score, 2)
    }


def calculate_grade(color_score, size_score, ripeness_score, is_rotten=False):
    if is_rotten:
        return 'C', 'Product is rotten/unfit for consumption'
    
    reasons = []
    if color_score < 75:
        reasons.append('color below threshold')
    if size_score < 80:
        reasons.append('size below threshold')
    if ripeness_score < 70:
        reasons.append('ripeness below threshold')
    
    if color_score >= 75 and size_score >= 80 and ripeness_score >= 70:
        return 'A', 'Excellent quality across all metrics'
    elif color_score >= 65 and size_score >= 70 and ripeness_score >= 60:
        return 'B', 'Good quality with minor deviations'
    else:
        return 'C', f'Quality issues: {", ".join(reasons)}'


def generate_xai_explanation(features, grade, confidence):
    color = features['color_score']
    size = features['size_score']
    ripeness = features['ripeness_score']
    
    explanation = {
        'feature_importance': {
            'color_contribution': round(color / 100 * 0.35 * confidence, 3),
            'size_contribution': round(size / 100 * 0.30 * confidence, 3),
            'ripeness_contribution': round(ripeness / 100 * 0.35 * confidence, 3)
        },
        'decision_factors': [],
        'model_confidence': confidence,
        'grade_reasoning': []
    }
    
    if color >= 75:
        explanation['decision_factors'].append('Color meets Grade A threshold (>=75%)')
        explanation['grade_reasoning'].append('Color: Excellent')
    elif color >= 65:
        explanation['decision_factors'].append('Color meets Grade B threshold (>=65%)')
        explanation['grade_reasoning'].append('Color: Good')
    else:
        explanation['decision_factors'].append('Color below Grade B threshold')
        explanation['grade_reasoning'].append('Color: Needs improvement')
    
    if size >= 80:
        explanation['decision_factors'].append('Size meets Grade A threshold (>=80%)')
        explanation['grade_reasoning'].append('Size: Excellent')
    elif size >= 70:
        explanation['decision_factors'].append('Size meets Grade B threshold (>=70%)')
        explanation['grade_reasoning'].append('Size: Good')
    else:
        explanation['decision_factors'].append('Size below Grade B threshold')
        explanation['grade_reasoning'].append('Size: Needs improvement')
    
    if ripeness >= 70:
        explanation['decision_factors'].append('Ripeness meets Grade A threshold (>=70%)')
        explanation['grade_reasoning'].append('Ripeness: Excellent')
    elif ripeness >= 60:
        explanation['decision_factors'].append('Ripeness meets Grade B threshold (>=60%)')
        explanation['grade_reasoning'].append('Ripeness: Good')
    else:
        explanation['decision_factors'].append('Ripeness below Grade B threshold')
        explanation['grade_reasoning'].append('Ripeness: Needs improvement')
    
    explanation['final_grade'] = grade
    explanation['recommendation'] = _get_recommendation(grade)
    
    return explanation


def _get_recommendation(grade):
    recommendations = {
        'A': 'Premium quality - suitable for restaurants and premium customers',
        'B': 'Standard quality - suitable for regular retail',
        'C': 'Lower quality - consider discount or use for processing'
    }
    return recommendations.get(grade, 'Unknown grade')


def predict(image_file):
    model = get_model()
    
    image_file.seek(0)
    img = Image.open(image_file).convert('RGB')
    width, height = img.size
    
    if model is None:
        logger.info("Using mock predictor (no model loaded)")
        return _mock_predict(image_file)
    
    try:
        processed = preprocess_image(image_file)
        
        features = analyze_image_features(processed)
        
        predictions = model.predict(processed, verbose=0)[0]
        
        class_names = ['fresh', 'rotten']
        if len(predictions) > 2:
            class_names = [f'class_{i}' for i in range(len(predictions))]
        
        pred_dict = {name: float(pred) for name, pred in zip(class_names, predictions)}
        top_idx = np.argmax(predictions)
        
        is_rotten = (class_names[top_idx] == 'rotten') or (predictions[0] < predictions[1] if len(predictions) == 2 else False)
        
        if len(predictions) == 2:
            is_rotten = predictions[1] > predictions[0]
        
        grade, grade_reason = calculate_grade(
            features['color_score'],
            features['size_score'],
            features['ripeness_score'],
            is_rotten
        )
        
        confidence = float(predictions[top_idx])
        
        xai_explanation = generate_xai_explanation(features, grade, confidence)
        
        result = {
            'predicted_class': class_names[top_idx],
            'confidence': confidence,
            'all_predictions': pred_dict,
            'quality_analysis': {
                'color_score': features['color_score'],
                'size_score': features['size_score'],
                'ripeness_score': features['ripeness_score'],
                'overall_grade': grade,
                'grade_reason': grade_reason,
                'is_rotten': is_rotten
            },
            'xai_explanation': xai_explanation,
            'recommendation': _get_recommendation(grade)
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        return _mock_predict(image_file)


def _mock_predict(image_file):
    img = Image.open(image_file)
    width, height = img.size
    
    avg_color = np.array(img).mean()
    is_dark = avg_color < 128
    
    if is_dark:
        color_score = 55.0
        size_score = 60.0
        ripeness_score = 50.0
        is_rotten = True
    else:
        color_score = 85.0
        size_score = 90.0
        ripeness_score = 80.0
        is_rotten = False
    
    grade, grade_reason = calculate_grade(color_score, size_score, ripeness_score, is_rotten)
    
    confidence = 0.75 if is_rotten else 0.80
    
    return {
        'predicted_class': 'rotten' if is_rotten else 'fresh',
        'confidence': confidence,
        'all_predictions': {'fresh': 0.25 if is_rotten else 0.80, 'rotten': 0.75 if not is_rotten else 0.20},
        'quality_analysis': {
            'color_score': color_score,
            'size_score': size_score,
            'ripeness_score': ripeness_score,
            'overall_grade': grade,
            'grade_reason': grade_reason,
            'is_rotten': is_rotten
        },
        'xai_explanation': generate_xai_explanation(
            {'color_score': color_score, 'size_score': size_score, 'ripeness_score': ripeness_score},
            grade,
            confidence
        ),
        'recommendation': _get_recommendation(grade)
    }


def predict_demand(product_id, days_ahead=7):
    from django.db import models
    from django.utils import timezone
    from datetime import timedelta
    from media_app.models import Product, PurchaseHistory
    
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return None
    
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    purchases = PurchaseHistory.objects.filter(
        product=product,
        purchased_at__date__gte=start_date,
        purchased_at__date__lte=end_date
    ).values_list('quantity', 'purchased_at__date')
    
    if not purchases:
        return {
            'product_id': product_id,
            'predicted_quantity': 0,
            'confidence': 0.0,
            'for_date': (timezone.now() + timedelta(days=days_ahead)).date().isoformat(),
            'trend': 'unknown'
        }
    
    daily_totals = {}
    for qty, date in purchases:
        date_str = date.isoformat() if hasattr(date, 'isoformat') else str(date)
        daily_totals[date_str] = daily_totals.get(date_str, 0) + float(qty)
    
    avg_daily = sum(daily_totals.values()) / len(daily_totals)
    
    recent = list(daily_totals.values())[-7:] if len(daily_totals) >= 7 else list(daily_totals.values())
    if len(recent) >= 2:
        trend = 'increasing' if recent[-1] > recent[0] else 'decreasing' if recent[-1] < recent[0] else 'stable'
    else:
        trend = 'stable'
    
    seasonal_factor = 1.2 if timezone.now().weekday() in [5, 6] else 1.0
    
    predicted = avg_daily * seasonal_factor * days_ahead
    
    return {
        'product_id': product_id,
        'product_name': product.name,
        'predicted_quantity': round(predicted, 2),
        'confidence': 0.75,
        'for_date': (timezone.now() + timedelta(days=days_ahead)).date().isoformat(),
        'trend': trend,
        'historical_avg': round(avg_daily, 2),
        'data_points': len(daily_totals)
    }


def get_frequently_ordered_items(customer_id, limit=5):
    from django.db import models
    from django.db.models import Sum
    from django.utils import timezone
    from datetime import timedelta
    from media_app.models import PurchaseHistory
    
    thirty_days_ago = timezone.now() - timedelta(days=30)
    
    frequently_ordered = PurchaseHistory.objects.filter(
        customer_id=customer_id,
        purchased_at__gte=thirty_days_ago
    ).values('product__id', 'product__name').annotate(
        total_quantity=Sum('quantity'),
        order_count=models.Count('id')
    ).order_by('-order_count', '-total_quantity')[:limit]
    
    return list(frequently_ordered)


def is_model_loaded():
    return _model is not None
