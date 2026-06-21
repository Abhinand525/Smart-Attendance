"""
Flask application factory for the Smart Attendance System.
"""

from flask import Flask, session
from datetime import timedelta
import os


def create_app(config=None):
    """
    Create and configure Flask application.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        Configured Flask app
    """
    app = Flask(__name__)
    
    # Default configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)
    app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    
    # Apply custom config
    if config:
        app.config.update(config)
    
    # Register blueprints
    from web.routes.auth import auth_bp
    from web.routes.dashboard import dashboard_bp
    from web.routes.students import students_bp
    from web.routes.attendance import attendance_bp
    from web.routes.api import api_bp
    from web.routes.teachers import teachers_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(attendance_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(teachers_bp)

    
    # Register template filters
    register_template_filters(app)
    
    return app


def register_template_filters(app):
    """Register custom Jinja2 filters."""
    
    @app.template_filter('datetime')
    def format_datetime(value, format='%Y-%m-%d %H:%M:%S'):
        """Format datetime object."""
        if value is None:
            return ''
        return value.strftime(format)
    
    @app.template_filter('date')
    def format_date(value):
        """Format date."""
        if value is None:
            return ''
        return value.strftime('%Y-%m-%d')
    
    @app.template_filter('time')
    def format_time(value):
        """Format time."""
        if value is None:
            return ''
        return value.strftime('%H:%M:%S')
    
    @app.template_filter('percentage')
    def format_percentage(value):
        """Format as percentage."""
        if value is None:
            return '0%'
        return f'{value:.1f}%'