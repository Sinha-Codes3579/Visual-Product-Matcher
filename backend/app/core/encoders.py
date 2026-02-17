import numpy as np
from PIL import Image
import io
import logging
from typing import Union
import tensorflow as tf
from transformers import CLIPModel, CLIPProcessor
import torch

logger = logging.getLogger(__name__)

class HybridEncoder:
    
    def __init__(self, primary_model="clip", dim=512):
        self.primary_model = primary_model
        self.dim = dim
        self._load_models()
    
    def _load_models(self):
        """Lazy load models"""
        self.clip_model = None
        self.clip_processor = None
        self.mobilenet_model = None
        
    def _get_clip_encoder(self):
        """Load CLIP model on demand"""
        if self.clip_model is None:
            logger.info("Loading CLIP model...")
            self.clip_model = CLIPModel.from_pretrained('openai/clip-vit-base-patch32')
            self.clip_processor = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
            self.clip_model.eval()
            if torch.cuda.is_available():
                self.clip_model = self.clip_model.cuda()
        return self.clip_model, self.clip_processor
    
    def _get_mobilenet_encoder(self):
        """Load MobileNetV2 on demand"""
        if self.mobilenet_model is None:
            logger.info("Loading MobileNetV2 model...")
            from tensorflow.keras.applications import MobileNetV2
            from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
            self.mobilenet_model = MobileNetV2(
                weights="imagenet", 
                include_top=False, 
                pooling="avg"
            )
        return self.mobilenet_model
    
    def encode_image_clip(self, image_bytes: bytes) -> np.ndarray:
        """Encode image using CLIP (512-dim)"""
        try:
            model, processor = self._get_clip_encoder()
            image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            inputs = processor(images=image, return_tensors="pt")
            
            if torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            with torch.no_grad():
                features = model.get_image_features(**inputs)
            
            features = features.cpu().numpy().flatten()
            # Normalize
            features = features / (np.linalg.norm(features) + 1e-10)
            return features.astype('float32')
            
        except Exception as e:
            logger.error(f"CLIP encoding failed: {e}")
            # Fallback to random but deterministic embedding
            return self._fallback_embedding(image_bytes)
    
    def encode_image_mobilenet(self, image_bytes: bytes) -> np.ndarray:
        """Encode image using MobileNetV2 (1280-dim reduced to 512)"""
        try:
            model = self._get_mobilenet_encoder()
            from tensorflow.keras.preprocessing import image as keras_image
            from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
            
            img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            img = img.resize((224, 224))
            img_array = keras_image.img_to_array(img)
            img_array = np.expand_dims(img_array, axis=0)
            img_array = preprocess_input(img_array)
            
            features = model.predict(img_array, verbose=0)
            features = features.flatten()
            
            # Reduce dimension from 1280 to 512 using PCA-like projection
            # For simplicity, we'll use a random projection matrix
            if not hasattr(self, 'projection_matrix'):
                np.random.seed(42)  # For reproducibility
                self.projection_matrix = np.random.randn(1280, 512).astype('float32')
                # Orthogonalize
                q, _ = np.linalg.qr(self.projection_matrix)
                self.projection_matrix = q
            
            features = np.dot(features, self.projection_matrix)
            features = features / (np.linalg.norm(features) + 1e-10)
            return features.astype('float32')
            
        except Exception as e:
            logger.error(f"MobileNet encoding failed: {e}")
            return self._fallback_embedding(image_bytes)
    
    def _fallback_embedding(self, image_bytes: bytes) -> np.ndarray:
        """Deterministic fallback based on image content"""
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            img = img.resize((64, 64))
            arr = np.asarray(img).astype('float32') / 255.0
            # Use image statistics as seed
            seed = int(arr.sum() * 1e6) % (2**31 - 1)
            rng = np.random.RandomState(seed)
            emb = rng.randn(self.dim).astype('float32')
            return emb / (np.linalg.norm(emb) + 1e-10)
        except:
            # Ultimate fallback - zeros
            return np.zeros(self.dim, dtype='float32')
    
    def encode_image(self, image_bytes: bytes) -> np.ndarray:
        """Main encoding function with fallback"""
        if self.primary_model == "clip":
            emb = self.encode_image_clip(image_bytes)
            # If CLIP fails, try MobileNet
            if np.all(emb == 0):
                emb = self.encode_image_mobilenet(image_bytes)
            return emb
        else:
            emb = self.encode_image_mobilenet(image_bytes)
            if np.all(emb == 0):
                emb = self.encode_image_clip(image_bytes)
            return emb
    
    def encode_text(self, text: str) -> np.ndarray:
        """Encode text using Sentence Transformers"""
        try:
            from sentence_transformers import SentenceTransformer
            if not hasattr(self, 'text_model'):
                self.text_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            emb = self.text_model.encode(text)
            emb = emb / (np.linalg.norm(emb) + 1e-10)
            return emb.astype('float32')
        except Exception as e:
            logger.error(f"Text encoding failed: {e}")
            h = abs(hash(text)) % (10**8)
            rng = np.random.RandomState(h)
            return rng.randn(self.dim).astype('float32')