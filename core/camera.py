"""
Threaded camera capture module supporting webcams and IP cameras.
Provides non-blocking frame access with automatic reconnection.
"""

import cv2
import numpy as np
import threading
import time
from typing import Optional, Tuple
from queue import Queue, Empty
from dataclasses import dataclass


@dataclass
class CameraConfig:
    """Camera configuration."""
    source: int | str = 0  # Webcam index or RTSP URL
    width: int = 640
    height: int = 480
    fps: int = 30
    reconnect_delay: int = 5  # seconds
    buffer_size: int = 1  # Number of frames to buffer


class ThreadedCamera:
    """Threaded camera capture for non-blocking frame access."""
    
    def __init__(self, config: Optional[CameraConfig] = None):
        """
        Initialize threaded camera.
        
        Args:
            config: CameraConfig object. If None, uses default webcam.
        """
        self.config = config or CameraConfig()
        
        self.capture: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.frame_lock = threading.Lock()
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # Statistics
        self.fps_actual = 0.0
        self.frame_count = 0
        self.error_count = 0
        
        print(f"[Camera] Configured for source: {self.config.source}")
    
    def start(self) -> bool:
        """
        Start camera capture thread.
        
        Returns:
            True if started successfully, False otherwise
        """
        if self.running:
            print("[Camera] Already running")
            return True
        
        # Open camera
        if not self._open_camera():
            return False
        
        # Start capture thread
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        
        print("[Camera] Started successfully")
        return True
    
    def stop(self) -> None:
        """Stop camera capture thread."""
        if not self.running:
            return
        
        print("[Camera] Stopping...")
        self.running = False
        
        # Wait for thread to finish
        if self.thread is not None:
            self.thread.join(timeout=2.0)
        
        # Release camera
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        
        print("[Camera] Stopped")
    
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read the latest frame.
        
        Returns:
            Tuple of (success, frame)
            - success: True if frame is available
            - frame: BGR image or None
        """
        with self.frame_lock:
            if self.frame is None:
                return False, None
            return True, self.frame.copy()
    
    def is_running(self) -> bool:
        """Check if camera is running."""
        return self.running
    
    def get_fps(self) -> float:
        """Get actual FPS."""
        return self.fps_actual
    
    def _open_camera(self) -> bool:
        """Open camera capture."""
        try:
            self.capture = cv2.VideoCapture(self.config.source)
            
            if not self.capture.isOpened():
                print(f"[Camera] Failed to open source: {self.config.source}")
                return False
            
            # Set camera properties
            self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.width)
            self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.height)
            self.capture.set(cv2.CAP_PROP_FPS, self.config.fps)
            
            # Verify settings
            actual_width = int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"[Camera] Opened at {actual_width}x{actual_height}")
            return True
            
        except Exception as e:
            print(f"[Camera] Error opening camera: {e}")
            return False
    
    def _capture_loop(self) -> None:
        """Main capture loop running in thread."""
        fps_start_time = time.time()
        fps_frame_count = 0
        
        while self.running:
            try:
                # Read frame
                ret, frame = self.capture.read()
                
                if not ret:
                    print("[Camera] Failed to read frame, attempting reconnect...")
                    self.error_count += 1
                    
                    # Try to reconnect
                    time.sleep(self.config.reconnect_delay)
                    self.capture.release()
                    if not self._open_camera():
                        continue
                    continue
                
                # Update frame
                with self.frame_lock:
                    self.frame = frame
                
                self.frame_count += 1
                fps_frame_count += 1
                
                # Calculate FPS every second
                elapsed = time.time() - fps_start_time
                if elapsed >= 1.0:
                    self.fps_actual = fps_frame_count / elapsed
                    fps_frame_count = 0
                    fps_start_time = time.time()
                
                # Control frame rate
                time.sleep(1.0 / self.config.fps)
                
            except Exception as e:
                print(f"[Camera] Error in capture loop: {e}")
                self.error_count += 1
                time.sleep(0.1)
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()


class MultiCamera:
    """Manage multiple camera sources simultaneously."""
    
    def __init__(self, configs: list[CameraConfig]):
        """
        Initialize multiple cameras.
        
        Args:
            configs: List of CameraConfig objects
        """
        self.cameras = [ThreadedCamera(config) for config in configs]
        self.camera_count = len(self.cameras)
        print(f"[MultiCamera] Initialized {self.camera_count} cameras")
    
    def start_all(self) -> list[bool]:
        """Start all cameras."""
        results = []
        for i, camera in enumerate(self.cameras):
            success = camera.start()
            results.append(success)
            print(f"[MultiCamera] Camera {i}: {'Started' if success else 'Failed'}")
        return results
    
    def stop_all(self) -> None:
        """Stop all cameras."""
        for camera in self.cameras:
            camera.stop()
    
    def read_all(self) -> list[Tuple[bool, Optional[np.ndarray]]]:
        """Read frames from all cameras."""
        return [camera.read() for camera in self.cameras]
    
    def __enter__(self):
        """Context manager entry."""
        self.start_all()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_all()


# Convenience function
def capture_from_camera(source: int | str = 0,
                       width: int = 640,
                       height: int = 480) -> Optional[np.ndarray]:
    """
    Capture a single frame from camera (blocking).
    
    Args:
        source: Camera index or RTSP URL
        width: Frame width
        height: Frame height
        
    Returns:
        BGR image or None
    """
    cap = cv2.VideoCapture(source)
    
    if not cap.isOpened():
        return None
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    
    ret, frame = cap.read()
    cap.release()
    
    return frame if ret else None