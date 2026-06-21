"""
Main application class.
"""

import tkinter as tk
from tkinter import ttk
from database.models import UserRole
from ui.styles import AppStyle, COLORS
from ui.components.login_dialog import LoginDialog
from ui.screens.admin_dashboard import AdminDashboard
from ui.screens.teacher_dashboard import TeacherDashboard
from ui.controllers.auth_controller import AuthController
from ui.controllers.student_controller import StudentController
from ui.controllers.attendance_controller import AttendanceController
from database.session import get_db_manager


class AttendanceApp(tk.Tk):
    """Main application window."""
    
    def __init__(self):
        """Initialize application."""
        super().__init__()
        
        # Window configuration
        self.title("Smart Attendance System")
        self.geometry("1400x900")
        self.minsize(1200, 700)
        
        # Set window icon
        import os
        import sys
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
        icon_path = os.path.join(base_path, 'app_icon.ico')
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass
        
        # Initialize database
        self.db_manager = get_db_manager()
        
        # Initialize controllers
        self.auth_controller = AuthController(self.db_manager)
        self.student_controller = StudentController(self.db_manager)
        self.attendance_controller = AttendanceController(self.db_manager)
        
        # Apply styling
        self.style = AppStyle(self)
        
        # Current user and screen
        self.current_user = None
        self.current_screen = None
        
        # Show login
        self._show_login()
    
    def _show_login(self):
        """Show login dialog."""
        login_dialog = LoginDialog(self, self.auth_controller)
        self.wait_window(login_dialog)
        
        if login_dialog.authenticated_user:
            self.current_user = login_dialog.authenticated_user
            self._show_dashboard()
        else:
            # User closed login dialog
            self.destroy()
    
    def _show_dashboard(self):
        """Show appropriate dashboard based on user role."""
        role=self.current_user["role"]
        if role == UserRole.ADMIN:
         self._show_admin_dashboard()
        elif role in (UserRole.ADMIN, UserRole.TEACHER):
         self._show_teacher_dashboard()
        else:
         self._show_teacher_dashboard()
  # Default to teacher view
    
    def _show_admin_dashboard(self):
        """Show admin dashboard."""
        self._cleanup_current_screen()
        
        self.current_screen = AdminDashboard(
            self,
            user=self.current_user,
            student_controller=self.student_controller,
            db_manager=self.db_manager,
            attendance_controller=self.attendance_controller
        )
        self.current_screen.pack(fill=tk.BOTH, expand=True)
    
    def _show_teacher_dashboard(self):
        """Show teacher dashboard."""
        self._cleanup_current_screen()
        
        self.current_screen = TeacherDashboard(
            self,
            user=self.current_user,
            student_controller=self.student_controller,
            attendance_controller=self.attendance_controller
        )
        self.current_screen.pack(fill=tk.BOTH, expand=True)
    
    def _cleanup_current_screen(self):
        """Cleanup current screen before switching."""
        if self.current_screen:
            if hasattr(self.current_screen, 'cleanup'):
                self.current_screen.cleanup()
            self.current_screen.destroy()
            self.current_screen = None

    def _logout(self):
        """Log out the current user and return to login screen."""
        self._cleanup_current_screen()
        self.current_user = None
        self._show_login()
    
    def run(self):
        """Run the application."""
        self.mainloop()