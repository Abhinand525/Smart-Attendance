"""
Login dialog for user authentication.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from ui.styles import COLORS, FONTS


class LoginDialog(tk.Toplevel):
    """Login dialog window."""
    
    def __init__(self, parent, auth_controller):
        """
        Initialize login dialog.
        
        Args:
            parent: Parent window
            auth_controller: Authentication controller
        """
        super().__init__(parent)
        
        self.auth_controller = auth_controller
        self.authenticated_user = None
        
        # Window configuration
        self.title("Smart Attendance System - Login")
        self.geometry("400x500")
        self.resizable(False, False)
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.winfo_screenheight() // 2) - (500 // 2)
        self.geometry(f"400x500+{x}+{y}")
        
        # Make modal
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create login form widgets."""
        # Main container
        main_frame = ttk.Frame(self, padding=40)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Logo/Title
        title_label = ttk.Label(
            main_frame,
            text="🎓 Attendance System",
            font=('Segoe UI', 24, 'bold'),
            foreground=COLORS['primary']
        )
        title_label.pack(pady=(0, 10))
        
        subtitle_label = ttk.Label(
            main_frame,
            text="Please login to continue",
            font=FONTS['body']
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Username field
        username_label = ttk.Label(main_frame, text="Username:", font=FONTS['body_bold'])
        username_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.username_entry = ttk.Entry(main_frame, font=FONTS['body'], width=30)
        self.username_entry.pack(fill=tk.X, pady=(0, 20))
        self.username_entry.focus()
        
        # Password field
        password_label = ttk.Label(main_frame, text="Password:", font=FONTS['body_bold'])
        password_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.password_entry = ttk.Entry(main_frame, font=FONTS['body'], show="●", width=30)
        self.password_entry.pack(fill=tk.X, pady=(0, 30))
        
        # Login button
        self.login_button = ttk.Button(
            main_frame,
            text="Login",
            command=self._handle_login,
            style='Primary.TButton'
        )
        self.login_button.pack(fill=tk.X, ipady=10)
        
        # Status label
        self.status_label = ttk.Label(
            main_frame,
            text="",
            font=FONTS['small'],
            foreground=COLORS['danger']
        )
        self.status_label.pack(pady=(10, 0))
        
        # Bind Enter key
        self.username_entry.bind('<Return>', lambda e: self.password_entry.focus())
        self.password_entry.bind('<Return>', lambda e: self._handle_login())
    
    def _handle_login(self):
        """Handle login button click."""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            self.status_label.config(text="Please enter both username and password")
            return
        
        # Disable button during authentication
        self.login_button.config(state='disabled', text='Authenticating...')
        self.status_label.config(text='')
        
        # Perform authentication
        success, user, message = self.auth_controller.login(username, password)
        
        if success:
            self.authenticated_user = user
            self.destroy()
        else:
            self.status_label.config(text=message)
            self.login_button.config(state='normal', text='Login')
            self.password_entry.delete(0, tk.END)
            self.password_entry.focus()