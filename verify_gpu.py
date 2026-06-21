
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import torch
from core.detector import FaceDetectorFactory

def main():
    print("=" * 60)
    print("GPU Verification Logic")
    print("=" * 60)
    
    # Check CUDA availability
    if torch.cuda.is_available():
        print(f"[System] CUDA is available: {torch.cuda.get_device_name(0)}")
        expected_device = 'cuda'
    else:
        print("[System] CUDA is NOT available. Fallback to CPU.")
        expected_device = 'cpu'
        
    print(f"[System] Expected device: {expected_device}")
    
    # Initialize Detector
    try:
        print("\n[Test] Initializing MTCNN Detector...")
        detector = FaceDetectorFactory.create('mtcnn')
        
        # Access the internal MTCNN model to check device
        # Note: detector.detector is the MTCNN model instance
        model_device = next(detector.detector.parameters()).device
        print(f"[Check] Model is on device: {model_device}")
        
        if str(model_device).startswith(expected_device):
            print("\n[Success] Detector initialized on the correct device.")
        else:
            print(f"\n[Failure] Detector initialized on {model_device}, expected {expected_device}.")
            
    except Exception as e:
        print(f"\n[Error] Failed to initialize detector: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
