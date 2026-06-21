"""
Test script to verify the complete face recognition pipeline.
Tests detection, recognition, and matching with live camera or test images.
"""

import cv2
import numpy as np
import time
from pathlib import Path

from core.detector import FaceDetectorFactory
from core.recognizer import FaceRecognizerFactory
from core.matcher import FaceMatcher, DistanceMetric
from core.camera import ThreadedCamera, CameraConfig


def draw_detection(frame: np.ndarray, detection, color=(0, 255, 0)):
    """Draw bounding box and landmarks on frame."""
    x1, y1, x2, y2 = detection.bbox
    
    # Draw bounding box
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    
    # Draw confidence
    label = f"{detection.confidence:.2f}"
    cv2.putText(frame, label, (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    # Draw landmarks if available
    if detection.landmarks is not None:
        for point in detection.landmarks:
            cv2.circle(frame, tuple(point.astype(int)), 2, (0, 0, 255), -1)


def test_detection_only():
    """Test face detection on camera feed."""
    print("\n=== Testing Face Detection ===\n")
    
    # Initialize detector
    detector = FaceDetectorFactory.create('mtcnn', min_face_size=40)
    
    # Initialize camera
    config = CameraConfig(source=0, width=640, height=480)
    camera = ThreadedCamera(config)
    
    if not camera.start():
        print("Failed to start camera")
        return
    
    print("Press 'q' to quit, 's' to switch detector")
    detector_type = 'mtcnn'
    
    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            # Detect faces
            start_time = time.time()
            detections = detector.detect(frame, min_confidence=0.9)
            detect_time = (time.time() - start_time) * 1000
            
            # Draw detections
            display_frame = frame.copy()
            for detection in detections:
                draw_detection(display_frame, detection)
            
            # Draw info
            info_text = f"Faces: {len(detections)} | Time: {detect_time:.1f}ms | FPS: {camera.get_fps():.1f}"
            cv2.putText(display_frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            cv2.imshow('Face Detection Test', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # Switch detector
                detector_type = 'retinaface' if detector_type == 'mtcnn' else 'mtcnn'
                detector = FaceDetectorFactory.create(detector_type)
                print(f"Switched to {detector_type}")
    
    finally:
        camera.stop()
        cv2.destroyAllWindows()


def test_full_pipeline():
    """Test complete detection + recognition + matching pipeline."""
    print("\n=== Testing Full Pipeline ===\n")
    
    # Initialize components
    detector = FaceDetectorFactory.create('mtcnn')
    recognizer = FaceRecognizerFactory.create('facenet')
    matcher = FaceMatcher(metric=DistanceMetric.COSINE, threshold=0.6)
    
    # Database of known faces (simulated)
    face_database = {}
    
    # Initialize camera
    config = CameraConfig(source=0, width=640, height=480)
    camera = ThreadedCamera(config)
    
    if not camera.start():
        print("Failed to start camera")
        return
    
    print("\nControls:")
    print("  'e' - Enroll current face (enter name in console)")
    print("  'r' - Recognize faces")
    print("  'c' - Clear database")
    print("  'q' - Quit")
    
    mode = 'detect'  # 'detect' or 'recognize'
    
    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            # Detect faces
            detections = detector.detect(frame, min_confidence=0.9)
            
            display_frame = frame.copy()
            
            # Process each detection
            for detection in detections:
                x1, y1, x2, y2 = detection.bbox
                
                if mode == 'recognize' and len(face_database) > 0:
                    # Extract face crop
                    face_crop = frame[y1:y2, x1:x2]
                    
                    if face_crop.size == 0:
                        continue
                    
                    # Generate embedding
                    try:
                        embedding = recognizer.generate_embedding(face_crop)
                        
                        # Match against database
                        best_match, _ = matcher.find_best_match(embedding, face_database)
                        
                        if best_match and best_match.is_match:
                            color = (0, 255, 0)
                            label = f"{best_match.matched_id} ({best_match.similarity:.2f})"
                        else:
                            color = (0, 0, 255)
                            label = "Unknown"
                        
                        # Draw result
                        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(display_frame, label, (x1, y1 - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                    except Exception as e:
                        print(f"Error processing face: {e}")
                else:
                    # Just draw detection
                    draw_detection(display_frame, detection)
            
            # Draw info
            info = f"Mode: {mode.upper()} | Database: {len(face_database)} faces | Detected: {len(detections)}"
            cv2.putText(display_frame, info, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            cv2.imshow('Full Pipeline Test', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('e'):
                # Enroll face
                if len(detections) > 0:
                    print("\nEnter name for this face: ", end='')
                    name = input().strip()
                    
                    if name:
                        # Use largest face
                        largest_face = max(detections, key=lambda d: d.area)
                        x1, y1, x2, y2 = largest_face.bbox
                        face_crop = frame[y1:y2, x1:x2]
                        
                        # Generate and store embedding
                        embedding = recognizer.generate_embedding(face_crop)
                        face_database[name] = embedding
                        
                        print(f"✓ Enrolled '{name}' (database size: {len(face_database)})")
                        mode = 'recognize'
                else:
                    print("No face detected for enrollment")
            
            elif key == ord('r'):
                mode = 'recognize'
                print("Switched to RECOGNIZE mode")
            
            elif key == ord('c'):
                face_database.clear()
                print("Database cleared")
                mode = 'detect'
    
    finally:
        camera.stop()
        cv2.destroyAllWindows()
        print(f"\nFinal database size: {len(face_database)}")


def test_static_images(image_paths: list[str]):
    """Test pipeline on static images."""
    print("\n=== Testing on Static Images ===\n")
    
    detector = FaceDetectorFactory.create('mtcnn')
    recognizer = FaceRecognizerFactory.create('facenet')
    
    embeddings = []
    
    for img_path in image_paths:
        print(f"\nProcessing: {img_path}")
        
        # Load image
        image = cv2.imread(img_path)
        if image is None:
            print(f"  ✗ Failed to load image")
            continue
        
        # Detect faces
        detections = detector.detect(image)
        print(f"  Found {len(detections)} face(s)")
        
        if len(detections) == 0:
            continue
        
        # Use largest face
        largest_face = max(detections, key=lambda d: d.area)
        x1, y1, x2, y2 = largest_face.bbox
        face_crop = image[y1:y2, x1:x2]
        
        # Generate embedding
        embedding = recognizer.generate_embedding(face_crop)
        embeddings.append((Path(img_path).stem, embedding))
        
        print(f"  ✓ Generated embedding (dim={len(embedding)})")
    
    # Compare all pairs
    if len(embeddings) >= 2:
        print(f"\n=== Comparing {len(embeddings)} embeddings ===\n")
        
        matcher = FaceMatcher(metric=DistanceMetric.COSINE, threshold=0.6)
        
        for i in range(len(embeddings)):
            for j in range(i + 1, len(embeddings)):
                name1, emb1 = embeddings[i]
                name2, emb2 = embeddings[j]
                
                result = matcher.match(emb1, emb2)
                status = "✓ MATCH" if result.is_match else "✗ NO MATCH"
                
                print(f"{name1} <-> {name2}: {status} (similarity={result.similarity:.3f})")


if __name__ == '__main__':
    print("=" * 60)
    print("Face Recognition Pipeline Test Suite")
    print("=" * 60)
    
    print("\nSelect test mode:")
    print("1. Detection only (live camera)")
    print("2. Full pipeline (live camera with enrollment)")
    print("3. Static images (provide image paths)")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == '1':
        test_detection_only()
    elif choice == '2':
        test_full_pipeline()
    elif choice == '3':
        print("\nEnter image paths (comma-separated):")
        paths = input().strip().split(',')
        paths = [p.strip() for p in paths if p.strip()]
        
        if paths:
            test_static_images(paths)
        else:
            print("No valid paths provided")
    else:
        print("Invalid choice")