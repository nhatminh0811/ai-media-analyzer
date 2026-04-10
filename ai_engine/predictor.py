import os
import numpy as np
from PIL import Image
import logging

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


def _mock_predict(image_file):
    img = Image.open(image_file)
    width, height = img.size
    
    avg_color = np.array(img).mean()
    is_dark = avg_color < 128
    
    if is_dark:
        return {
            'predicted_class': 'rotten',
            'confidence': 0.75,
            'all_predictions': {'fresh': 0.25, 'rotten': 0.75}
        }
    else:
        return {
            'predicted_class': 'fresh',
            'confidence': 0.80,
            'all_predictions': {'fresh': 0.80, 'rotten': 0.20}
        }


def predict(image_file):
    model = get_model()
    
    if model is None:
        logger.info("Using mock predictor (no model loaded)")
        return _mock_predict(image_file)
    
    try:
        processed = preprocess_image(image_file)
        predictions = model.predict(processed, verbose=0)[0]
        
        class_names = ['fresh', 'rotten']
        if len(predictions) > 2:
            class_names = [f'class_{i}' for i in range(len(predictions))]
        
        pred_dict = {name: float(pred) for name, pred in zip(class_names, predictions)}
        top_idx = np.argmax(predictions)
        
        return {
            'predicted_class': class_names[top_idx],
            'confidence': float(predictions[top_idx]),
            'all_predictions': pred_dict
        }
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        return _mock_predict(image_file)


def is_model_loaded():
    return _model is not None