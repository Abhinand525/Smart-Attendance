"""
Face detection module supporting MTCNN and RetinaFace.
Handles multi-face detection with bounding boxes and landmarks.
"""

import cv2
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import torch


@dataclass
class DetectionResult:
    """Container for face detection results."""
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float
    landmarks: Optional[np.ndarray] = None  # 5 facial landmarks (eyes, nose, mouth)
    
    @property
    def area(self) -> int:
        """Calculate bounding box area."""
        x1, y1, x2, y2 = self.bbox
        return (x2 - x1) * (y2 - y1)
    
    @property
    def center(self) -> Tuple[int, int]:
        """Get center point of bounding box."""
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)


class BaseFaceDetector(ABC):
    """Abstract base class for face detectors."""
    
    def __init__(self, device: Optional[str] = None):
        """
        Initialize detector.
        
        Args:
            device: 'cuda' or 'cpu'. If None, auto-detect.
        """
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device
        
        print(f"[{self.__class__.__name__}] Using device: {self.device}")
    
    @abstractmethod
    def detect(self, image: np.ndarray, min_confidence: float = 0.9) -> List[DetectionResult]:
        """
        Detect faces in image.
        
        Args:
            image: BGR image from OpenCV
            min_confidence: Minimum detection confidence threshold
            
        Returns:
            List of DetectionResult objects
        """
        pass
    
    def _validate_image(self, image: np.ndarray) -> None:
        """Validate input image format."""
        if image is None or len(image.shape) != 3:
            raise ValueError("Image must be a 3-channel BGR numpy array")
        if image.shape[2] != 3:
            raise ValueError(f"Expected 3 channels, got {image.shape[2]}")


class MTCNNDetector(BaseFaceDetector):
    """Face detector using MTCNN (Multi-task Cascaded Convolutional Networks)."""
    
    def __init__(self, device: Optional[str] = None, min_face_size: int = 20):
        """
        Initialize MTCNN detector.
        
        Args:
            device: 'cuda' or 'cpu'
            min_face_size: Minimum face size to detect (pixels)
        """
        super().__init__(device)
        
        try:
            from facenet_pytorch import MTCNN as MTCNNModel
        except ImportError:
            raise ImportError("facenet-pytorch not installed. Run: pip install facenet-pytorch")
        
        # Initialize MTCNN with the correct device
        self.detector = MTCNNModel(min_face_size=min_face_size, device=self.device)
        print(f"[MTCNN] Initialized with min_face_size={min_face_size} on device={self.device}")
    

    def detect(self, image: np.ndarray, min_confidence: float = 0.9) -> List[DetectionResult]:
        self._validate_image(image)

        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        boxes, probs = self.detector.detect(rgb_image)

        results = []
        if boxes is None:
            return results

        for box, prob in zip(boxes, probs):
            if prob is None or prob < min_confidence:
                continue

            x1, y1, x2, y2 = map(int, box)
            bbox = (max(0, x1), max(0, y1), x2, y2)

            results.append(DetectionResult(
                bbox=bbox,
                confidence=float(prob),
                landmarks=None
            ))

        return results



class RetinaFaceDetector(BaseFaceDetector):
    """Face detector using RetinaFace (state-of-the-art single-stage detector)."""
    
    def __init__(self, device: Optional[str] = None, network: str = 'resnet50'):
        """
        Initialize RetinaFace detector.
        
        Args:
            device: 'cuda' or 'cpu'
            network: Backbone network ('resnet50' or 'mobilenet')
        """
        super().__init__(device)
        
        try:
            from retinaface import RetinaFace as RetinaModel
        except ImportError:
            raise ImportError("retinaface-pytorch not installed. Run: pip install retinaface-pytorch")
        
        self.detector = RetinaModel
        self.network = network
        print(f"[RetinaFace] Initialized with backbone={network}")
    
    def detect(self, image: np.ndarray, min_confidence: float = 0.9) -> List[DetectionResult]:
        """Detect faces using RetinaFace."""
        self._validate_image(image)
        
        # RetinaFace expects RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect faces (returns dict with face_1, face_2, etc.)
        detections = self.detector.detect_faces(rgb_image, threshold=min_confidence)
        
        if detections is None or len(detections) == 0:
            return []
        
        results = []
        for face_key, face_data in detections.items():
            confidence = face_data['score']
            
            # Extract bounding box (x1, y1, x2, y2)
            facial_area = face_data['facial_area']
            bbox = tuple(facial_area)
            
            # Extract landmarks
            landmarks_dict = face_data['landmarks']
            landmarks = np.array([
                landmarks_dict['left_eye'],
                landmarks_dict['right_eye'],
                landmarks_dict['nose'],
                landmarks_dict['mouth_left'],
                landmarks_dict['mouth_right']
            ])
            
            results.append(DetectionResult(
                bbox=bbox,
                confidence=confidence,
                landmarks=landmarks
            ))
        
        return results


class FaceDetectorFactory:
    """Factory for creating face detectors."""
    
    @staticmethod
    def create(detector_type: str = 'mtcnn', **kwargs) -> BaseFaceDetector:
        """
        Create a face detector instance.
        
        Args:
            detector_type: 'mtcnn' or 'retinaface'
            **kwargs: Additional arguments for detector initialization
            
        Returns:
            Face detector instance
        """
        detector_type = detector_type.lower()
        
        if detector_type == 'mtcnn':
            return MTCNNDetector(**kwargs)
        elif detector_type == 'retinaface':
            return RetinaFaceDetector(**kwargs)
        else:
            raise ValueError(f"Unknown detector type: {detector_type}. Choose 'mtcnn' or 'retinaface'")


# Convenience function
def detect_faces(image: np.ndarray, 
                 detector_type: str = 'mtcnn',
                 min_confidence: float = 0.9,
                 **kwargs) -> List[DetectionResult]:
    """
    Convenience function to detect faces with specified detector.
    
    Args:
        image: BGR image from OpenCV
        detector_type: 'mtcnn' or 'retinaface'
        min_confidence: Minimum detection confidence
        **kwargs: Additional detector arguments
        
    Returns:
        List of DetectionResult objects
    """
    detector = FaceDetectorFactory.create(detector_type, **kwargs)
    return detector.detect(image, min_confidence)