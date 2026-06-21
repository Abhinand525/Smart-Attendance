"""
Video frame widget for displaying camera feed.
Handles threading and frame updates.
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import cv2
import numpy as np
from threading import Thread, Event
import time


class VideoFrame(ttk.Frame):
    """Widget for displaying live camera feed."""
    
    def __init__(self, parent, width=640, height=480, **kwargs):
        """
        Initialize video frame.
        
        Args:
            parent: Parent widget
            width: Frame width
            height: Frame height
        """
        super().__init__(parent, **kwargs)
        
        self.width = width
        self.height = height
        
        # Create canvas for video display
        self.canvas = tk.Canvas(
            self,
            width=width,
            height=height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()
        
        # Current frame
        self.current_frame = None
        self.photo_image = None
        
        # Display "No Camera" text initially
        self.canvas.create_text(
            width // 2,
            height // 2,
            text="No Camera Feed",
            fill='white',
            font=('Arial', 16)
        )
    
    def update_frame(self, frame: np.ndarray):
        """
        Update displayed frame.
        
        Args:
            frame: OpenCV BGR image
        """
        if frame is None or frame.size == 0:
            return
        
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Resize to fit canvas
            h, w = rgb_frame.shape[:2]
            aspect = w / h
            
            if aspect > self.width / self.height:
                # Width is limiting factor
                new_w = self.width
                new_h = int(self.width / aspect)
            else:
                # Height is limiting factor
                new_h = self.height
                new_w = int(self.height * aspect)
            
            rgb_frame = cv2.resize(rgb_frame, (new_w, new_h))
            
            # Convert to PIL Image
            pil_image = Image.fromarray(rgb_frame)
            
            # Convert to PhotoImage
            self.photo_image = ImageTk.PhotoImage(image=pil_image)
            
            # Update canvas
            self.canvas.delete("all")
            self.canvas.create_image(
                self.width // 2,
                self.height // 2,
                image=self.photo_image,
                anchor=tk.CENTER
            )
            
            self.current_frame = frame
            
        except Exception as e:
            print(f"Error updating frame: {e}")
    
    def clear(self):
        """Clear the video feed."""
        self.canvas.delete("all")
        self.canvas.create_text(
            self.width // 2,
            self.height // 2,
            text="Camera Stopped",
            fill='white',
            font=('Arial', 16)
        )
        self.current_frame = None
        self.photo_image = None