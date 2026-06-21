"""
Authentication and authorization decorators.
"""

from functools import wraps
from flask import session, redirect, url_for, flash, abort


def login_required(f):
    """Require user to be logged in."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Require user to be admin."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        if session.get('user_role') != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


def teacher_required(f):
    """Require user to be teacher or admin."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        
        user_role = session.get('user_role')
        if user_role not in ['admin', 'teacher']:
            flash('Access denied. Teacher privileges required.', 'danger')
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function