"""
Face recognition module supporting FaceNet and ArcFace.
Generates face embeddings for similarity comparison.
"""

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from abc import ABC, abstractmethod
from typing import Optional, Tuple
from PIL import Image


class BaseFaceRecognizer(ABC):
    """Abstract base class for face recognizers."""
    
    def __init__(self, device: Optional[str] = None):
        """
        Initialize recognizer.
        
        Args:
            device: 'cuda' or 'cpu'. If None, auto-detect.
        """
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        print(f"[{self.__class__.__name__}] Using device: {self.device}")
    
    @abstractmethod
    def generate_embedding(self, face_image: np.ndarray) -> np.ndarray:
        """
        Generate face embedding vector.
        
        Args:
            face_image: Aligned face crop (BGR or RGB)
            
        Returns:
            Normalized embedding vector (1D numpy array)
        """
        pass
    
    @abstractmethod
    def get_embedding_size(self) -> int:
        """Get the dimensionality of embedding vectors."""
        pass
    
    def _preprocess_face(self, face_image: np.ndarray, 
                        target_size: Tuple[int, int]) -> Image.Image:
        """
        Preprocess face image for model input.
        
        Args:
            face_image: Face crop (BGR or RGB)
            target_size: (width, height) for resizing
            
        Returns:
            PIL Image ready for model
        """
        # Convert BGR to RGB if needed
        if len(face_image.shape) == 3 and face_image.shape[2] == 3:
            # Assume BGR from OpenCV
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
        else:
            face_rgb = face_image
        
        # Convert to PIL and resize
        pil_image = Image.fromarray(face_rgb)
        pil_image = pil_image.resize(target_size, Image.BILINEAR)
        
        return pil_image


class FaceNetRecognizer(BaseFaceRecognizer):
    """Face recognizer using FaceNet (Inception-ResNet-v1)."""
    
    def __init__(self, device: Optional[str] = None, pretrained: str = 'vggface2'):
        """
        Initialize FaceNet recognizer.
        
        Args:
            device: 'cuda' or 'cpu'
            pretrained: Pretrained weights ('vggface2' or 'casia-webface')
        """
        super().__init__(device)
        
        try:
            from facenet_pytorch import InceptionResnetV1
        except ImportError:
            raise ImportError("facenet-pytorch not installed. Run: pip install facenet-pytorch")
        
        # Load pretrained model
        self.model = InceptionResnetV1(pretrained=pretrained).eval().to(self.device)
        self.embedding_size = 512
        
        print(f"[FaceNet] Loaded with pretrained weights: {pretrained}")
    
    def generate_embedding(self, face_image: np.ndarray) -> np.ndarray:
        """Generate 512-dim FaceNet embedding."""
        # Preprocess to 160x160 (FaceNet input size)
        pil_face = self._preprocess_face(face_image, target_size=(160, 160))
        
        # Convert to tensor and normalize to [-1, 1]
        face_tensor = torch.tensor(np.array(pil_face)).permute(2, 0, 1).float()
        face_tensor = (face_tensor - 127.5) / 128.0
        face_tensor = face_tensor.unsqueeze(0).to(self.device)
        
        # Generate embedding
        with torch.no_grad():
            embedding = self.model(face_tensor)
        
        # Normalize to unit vector
        embedding = F.normalize(embedding, p=2, dim=1)
        
        return embedding.cpu().numpy().flatten()
    
    def get_embedding_size(self) -> int:
        """FaceNet produces 512-dimensional embeddings."""
        return self.embedding_size


class ArcFaceRecognizer(BaseFaceRecognizer):
    """Face recognizer using ArcFace (Additive Angular Margin Loss)."""
    
    def __init__(self, device: Optional[str] = None):
        """
        Initialize ArcFace recognizer.
        
        Note: This uses a simplified version. For production, consider using
        insightface library or custom trained ArcFace models.
        
        Args:
            device: 'cuda' or 'cpu'
        """
        super().__init__(device)
        
        # For this implementation, we'll use FaceNet as ArcFace requires
        # custom trained models not easily available in pip packages
        # In production, use insightface library or load custom .pth weights
        
        try:
            from facenet_pytorch import InceptionResnetV1
        except ImportError:
            raise ImportError("facenet-pytorch not installed. Run: pip install facenet-pytorch")
        
        # Using FaceNet backbone for demonstration
        # Replace with actual ArcFace model in production
        self.model = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)
        self.embedding_size = 512
        
        print("[ArcFace] Using FaceNet backbone (replace with ArcFace model in production)")
    
    def generate_embedding(self, face_image: np.ndarray) -> np.ndarray:
        """Generate 512-dim embedding (same as FaceNet for this demo)."""
        # Preprocess to 160x160
        pil_face = self._preprocess_face(face_image, target_size=(160, 160))
        
        # Convert to tensor and normalize
        face_tensor = torch.tensor(np.array(pil_face)).permute(2, 0, 1).float()
        face_tensor = (face_tensor - 127.5) / 128.0
        face_tensor = face_tensor.unsqueeze(0).to(self.device)
        
        # Generate embedding
        with torch.no_grad():
            embedding = self.model(face_tensor)
        
        # L2 normalization
        embedding = F.normalize(embedding, p=2, dim=1)
        
        return embedding.cpu().numpy().flatten()
    
    def get_embedding_size(self) -> int:
        """ArcFace produces 512-dimensional embeddings."""
        return self.embedding_size


class FaceRecognizerFactory:
    """Factory for creating face recognizers."""
    
    @staticmethod
    def create(recognizer_type: str = 'facenet', **kwargs) -> BaseFaceRecognizer:
        """
        Create a face recognizer instance.
        
        Args:
            recognizer_type: 'facenet' or 'arcface'
            **kwargs: Additional arguments for recognizer initialization
            
        Returns:
            Face recognizer instance
        """
        recognizer_type = recognizer_type.lower()
        
        if recognizer_type == 'facenet':
            return FaceNetRecognizer(**kwargs)
        elif recognizer_type == 'arcface':
            return ArcFaceRecognizer(**kwargs)
        else:
            raise ValueError(f"Unknown recognizer type: {recognizer_type}. Choose 'facenet' or 'arcface'")


# Convenience function
def generate_embedding(face_image: np.ndarray, 
                       recognizer_type: str = 'facenet',
                       **kwargs) -> np.ndarray:
    """
    Convenience function to generate face embedding.
    
    Args:
        face_image: Aligned face crop (BGR or RGB)
        recognizer_type: 'facenet' or 'arcface'
        **kwargs: Additional recognizer arguments
        
    Returns:
        Normalized embedding vector
    """
    recognizer = FaceRecognizerFactory.create(recognizer_type, **kwargs)
    return recognizer.generate_embedding(face_image)