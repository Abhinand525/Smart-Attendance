"""
Dashboard routes.
"""

from flask import Blueprint, render_template, session
from web.utils.decorators import login_required
from database.session import get_db_manager
from database.repositories import (
    StudentRepository, AttendanceSessionRepository, AttendanceRepository
)
from datetime import datetime, timedelta, timezone

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard page."""
    user_role = session.get('user_role')
    
    if user_role == 'admin':
        return render_template('dashboard/admin.html', **get_admin_stats())
    else:
        return render_template('dashboard/teacher.html', **get_teacher_stats())


def get_admin_stats():
    """Get statistics for admin dashboard."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        student_repo = StudentRepository(db_session)
        session_repo = AttendanceSessionRepository(db_session)
        attendance_repo = AttendanceRepository(db_session)
        
        # Total students
        total_students = len(student_repo.get_all(active_only=True))
        
        # Students with embeddings
        students_enrolled = len(student_repo.get_students_with_embeddings())
        
        # Total sessions (all time)
        from database.models import AttendanceSession
        total_sessions = db_session.query(AttendanceSession).count()
        
        # Active sessions today
        today = datetime.now(timezone.utc).date()
        active_sessions = db_session.query(AttendanceSession).filter(
            AttendanceSession.is_active == True,
            AttendanceSession.is_closed == False
        ).count()
        
        # Recent sessions
        recent_sessions = session_repo.get_by_date_range(
            datetime.now(timezone.utc) - timedelta(days=7),
            datetime.now(timezone.utc)
        )
        
        return {
            'total_students': total_students,
            'students_enrolled': students_enrolled,
            'total_sessions': total_sessions,
            'active_sessions': active_sessions,
            'recent_sessions': recent_sessions[:10]
        }


def get_teacher_stats():
    """Get statistics for teacher dashboard."""
    db_manager = get_db_manager()
    user_id = session.get('user_id')
    
    with db_manager.session_scope() as db_session:
        session_repo = AttendanceSessionRepository(db_session)
        
        # Sessions created by this teacher
        from database.models import AttendanceSession
        my_sessions = db_session.query(AttendanceSession).filter_by(
            created_by=user_id
        ).order_by(AttendanceSession.session_date.desc()).limit(10).all()
        
        # Active sessions
        active_sessions = db_session.query(AttendanceSession).filter_by(
            created_by=user_id,
            is_active=True,
            is_closed=False
        ).all()
        
        return {
            'my_sessions': my_sessions,
            'active_sessions': active_sessions
        }