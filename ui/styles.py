"""
UI styling and theme configuration.
"""

from tkinter import ttk
from ttkthemes import ThemedStyle

# Color palette
COLORS = {
    'primary': '#2563eb',      # Blue
    'primary_dark': '#1e40af',
    'success': '#10b981',      # Green
    'danger': '#ef4444',       # Red
    'warning': '#f59e0b',      # Orange
    'background': '#f9fafb',
    'surface': '#ffffff',
    'text_primary': '#111827',
    'text_secondary': '#6b7280',
    'border': '#e5e7eb',
    'sidebar': '#1f2937',      # Dark gray
}

# Font configurations
FONTS = {
    'heading': ('Segoe UI', 18, 'bold'),
    'subheading': ('Segoe UI', 14, 'bold'),
    'body': ('Segoe UI', 10),
    'body_bold': ('Segoe UI', 10, 'bold'),
    'small': ('Segoe UI', 9),
    'button': ('Segoe UI', 10, 'bold'),
}


class AppStyle:
    """Application styling manager."""
    
    def __init__(self, root):
        """
        Initialize application styling.
        
        Args:
            root: Tkinter root window
        """
        self.root = root
        self.style = ThemedStyle(root)
        self._setup_theme()
        self._configure_styles()
    
    def _setup_theme(self):
        """Setup base theme."""
        # Use 'arc' theme as base (modern, clean)
        available_themes = self.style.get_themes()
        
        if 'arc' in available_themes:
            self.style.set_theme('arc')
        elif 'clam' in available_themes:
            self.style.set_theme('clam')
        else:
            # Fallback to default
            self.style.set_theme('default')
    
    def _configure_styles(self):
        """Configure custom styles."""
        
        # Main frame
        self.style.configure(
            'Main.TFrame',
            background=COLORS['background']
        )
        
        # Sidebar frame
        self.style.configure(
            'Sidebar.TFrame',
            background=COLORS['sidebar']
        )
        
        # Card frame (white surface)
        self.style.configure(
            'Card.TFrame',
            background=COLORS['surface'],
            relief='flat',
            borderwidth=1
        )
        
        # Buttons
        self.style.configure(
            'Primary.TButton',
            font=FONTS['button'],
            padding=10,
            background=COLORS['primary']
        )
        
        self.style.configure(
            'Success.TButton',
            font=FONTS['button'],
            padding=10,
            background=COLORS['success']
        )
        
        self.style.configure(
            'Danger.TButton',
            font=FONTS['button'],
            padding=10,
            background=COLORS['danger']
        )
        
        # Labels
        self.style.configure(
            'Heading.TLabel',
            font=FONTS['heading'],
            background=COLORS['background'],
            foreground=COLORS['text_primary']
        )
        
        self.style.configure(
            'Subheading.TLabel',
            font=FONTS['subheading'],
            background=COLORS['background'],
            foreground=COLORS['text_primary']
        )
        
        self.style.configure(
            'Body.TLabel',
            font=FONTS['body'],
            background=COLORS['background'],
            foreground=COLORS['text_primary']
        )
        
        self.style.configure(
            'Sidebar.TLabel',
            font=FONTS['body_bold'],
            background=COLORS['sidebar'],
            foreground='white'
        )
        
        # Entry fields
        self.style.configure(
            'Custom.TEntry',
            font=FONTS['body'],
            padding=8
        )
        
        # Treeview (tables)
        self.style.configure(
            'Custom.Treeview',
            font=FONTS['body'],
            rowheight=30
        )
        
        self.style.configure(
            'Custom.Treeview.Heading',
            font=FONTS['body_bold']
        )