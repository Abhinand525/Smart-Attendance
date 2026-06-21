"""
Teacher management routes (admin only).
Allows admin to create, list, and deactivate teacher accounts.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from web.utils.decorators import login_required, admin_required
from database.session import get_db_manager
from database.auth import AuthenticationService
from database.models import User, UserRole

teachers_bp = Blueprint('teachers', __name__)


@teachers_bp.route('/teachers')
@login_required
@admin_required
def list_teachers():
    """List all teacher accounts."""
    db_manager = get_db_manager()
    with db_manager.session_scope() as db_session:
        teachers = db_session.query(User).filter_by(role=UserRole.TEACHER).order_by(User.full_name).all()
        # Convert to dicts while session is open
        teachers_data = [
            {
                'id': t.id,
                'full_name': t.full_name or t.username,
                'username': t.username,
                'email': t.email,
                'subject': t.subject or '—',
                'is_active': t.is_active,
                'last_login': t.last_login.strftime('%Y-%m-%d %H:%M') if t.last_login else 'Never',
            }
            for t in teachers
        ]
    return render_template('teachers/list.html', teachers=teachers_data)


@teachers_bp.route('/teachers/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_teacher():
    """Add a new teacher account."""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        username = request.form.get('username', '').strip()
        subject = request.form.get('subject', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not username:
            errors.append('Username is required.')
        if not subject:
            errors.append('Subject is required.')
        if not email:
            errors.append('Email is required.')
        if not password:
            errors.append('Password is required.')
        elif len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        elif password != confirm_password:
            errors.append('Passwords do not match.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template('teachers/add.html',
                                   form_data=request.form)

        db_manager = get_db_manager()
        with db_manager.session_scope() as db_session:
            auth_service = AuthenticationService(db_session)
            success, user, message = auth_service.register_user(
                username=username,
                password=password,
                email=email,
                role=UserRole.TEACHER,
                full_name=full_name,
                subject=subject
            )

        if success:
            flash(f'Teacher account "{username}" created successfully for subject "{subject}".', 'success')
            return redirect(url_for('teachers.list_teachers'))
        else:
            flash(f'Error: {message}', 'danger')
            return render_template('teachers/add.html', form_data=request.form)

    return render_template('teachers/add.html', form_data={})


@teachers_bp.route('/teachers/<int:teacher_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_teacher(teacher_id):
    """Activate or deactivate a teacher account."""
    db_manager = get_db_manager()
    with db_manager.session_scope() as db_session:
        teacher = db_session.query(User).filter_by(id=teacher_id, role=UserRole.TEACHER).first()
        if not teacher:
            flash('Teacher not found.', 'danger')
            return redirect(url_for('teachers.list_teachers'))
        teacher.is_active = not teacher.is_active
        action = 'activated' if teacher.is_active else 'deactivated'
        name = teacher.full_name or teacher.username
    flash(f'Teacher "{name}" has been {action}.', 'success')
    return redirect(url_for('teachers.list_teachers'))


@teachers_bp.route('/teachers/<int:teacher_id>/reset-password', methods=['POST'])
@login_required
@admin_required
def reset_teacher_password(teacher_id):
    """Admin resets a teacher's password."""
    new_password = request.form.get('new_password', '').strip()
    if not new_password or len(new_password) < 6:
        flash('New password must be at least 6 characters.', 'danger')
        return redirect(url_for('teachers.list_teachers'))

    db_manager = get_db_manager()
    with db_manager.session_scope() as db_session:
        teacher = db_session.query(User).filter_by(id=teacher_id, role=UserRole.TEACHER).first()
        if not teacher:
            flash('Teacher not found.', 'danger')
            return redirect(url_for('teachers.list_teachers'))
        from database.auth import PasswordHasher
        teacher.password_hash = PasswordHasher.hash_password(new_password)
        name = teacher.full_name or teacher.username
    flash(f'Password for "{name}" has been reset successfully.', 'success')
    return redirect(url_for('teachers.list_teachers'))
