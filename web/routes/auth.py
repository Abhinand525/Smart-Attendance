"""
Authentication routes.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.session import get_db_manager
from database.auth import AuthenticationService

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    # Redirect if already logged in
    if 'user_id' in session:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')
        
        # Authenticate
        db_manager = get_db_manager()
        
        with db_manager.session_scope() as db_session:
            auth_service = AuthenticationService(db_session)
            success, user, message = auth_service.login(username, password)
            
            if success:
                # Set session
                session.permanent = True
                session['user_id'] = user.id
                session['username'] = user.username
                session['user_role'] = user.role.value
                session['full_name'] = user.full_name
                session['subject'] = user.subject  # Store subject for teacher display
                
                flash(f'Welcome back, {user.full_name or user.username}!', 'success')
                return redirect(url_for('dashboard.index'))
            else:
                flash(message, 'danger')
    
    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    """Logout user."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
def change_password():
    """Allow any logged-in user to change their own password."""
    if 'user_id' not in session:
        flash('Please log in to access this page.', 'warning')
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not old_password or not new_password or not confirm_password:
            flash('All fields are required.', 'danger')
            return render_template('change_password.html')

        if len(new_password) < 6:
            flash('New password must be at least 6 characters.', 'danger')
            return render_template('change_password.html')

        if new_password != confirm_password:
            flash('New passwords do not match.', 'danger')
            return render_template('change_password.html')

        db_manager = get_db_manager()
        with db_manager.session_scope() as db_session:
            auth_service = AuthenticationService(db_session)
            success, message = auth_service.change_password(
                user_id=session['user_id'],
                old_password=old_password,
                new_password=new_password
            )

        if success:
            flash('Password changed successfully! Please log in again with your new password.', 'success')
            session.clear()
            return redirect(url_for('auth.login'))
        else:
            flash(f'Error: {message}', 'danger')

    return render_template('change_password.html')