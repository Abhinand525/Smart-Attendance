"""
Attendance management routes.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for
from web.utils.decorators import login_required, teacher_required
from web.utils.helpers import generate_csv_response
from database.session import get_db_manager
from database.repositories import (
    AttendanceSessionRepository, AttendanceRepository, StudentRepository
)
from datetime import datetime, timedelta, timezone

attendance_bp = Blueprint('attendance', __name__, url_prefix='/attendance')


@attendance_bp.route('/sessions')
@login_required
def sessions():
    """List all attendance sessions."""
    db_manager = get_db_manager()
    
    # Get filter parameters
    course_code = request.args.get('course', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    with db_manager.session_scope() as db_session:
        session_repo = AttendanceSessionRepository(db_session)
        
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                end = datetime.strptime(end_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                sessions_list = session_repo.get_by_date_range(start, end)
            except ValueError:
                flash('Invalid date format.', 'danger')
                sessions_list = []
        elif course_code:
            sessions_list = session_repo.get_by_course(course_code)
        else:
            # Default: last 30 days
            end = datetime.now(timezone.utc)
            start = end - timedelta(days=30)
            sessions_list = session_repo.get_by_date_range(start, end)
        
        # Get unique course codes for filter
        from database.models import AttendanceSession
        all_sessions = db_session.query(AttendanceSession).all()
        course_codes = sorted(set(s.course_code for s in all_sessions if s.course_code))
        
        return render_template(
            'attendance/sessions.html',
            sessions=sessions_list,
            course_codes=course_codes,
            selected_course=course_code,
            start_date=start_date,
            end_date=end_date
        )


@attendance_bp.route('/sessions/<int:session_id>')
@login_required
def session_detail(session_id):
    """View session details and attendance records."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        session_repo = AttendanceSessionRepository(db_session)
        attendance_repo = AttendanceRepository(db_session)
        
        session_obj = session_repo.get_by_id(session_id)
        
        if not session_obj:
            flash('Session not found.', 'danger')
            return redirect(url_for('attendance.sessions'))
        
        # Get attendance records
        records = attendance_repo.get_by_session(session_id)
        
        # Calculate statistics
        total_marked = len(records)
        present_count = sum(1 for r in records if r.status.value == 'present')
        avg_confidence = sum(r.similarity_score for r in records if r.similarity_score) / total_marked if total_marked > 0 else 0
        
        return render_template(
            'attendance/session_detail.html',
            session=session_obj,
            records=records,
            total_marked=total_marked,
            present_count=present_count,
            avg_confidence=avg_confidence
        )


@attendance_bp.route('/sessions/<int:session_id>/export')
@login_required
def export_session(session_id):
    """Export session attendance to CSV."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        session_repo = AttendanceSessionRepository(db_session)
        attendance_repo = AttendanceRepository(db_session)
        
        session_obj = session_repo.get_by_id(session_id)
        
        if not session_obj:
            flash('Session not found.', 'danger')
            return redirect(url_for('attendance.sessions'))
        
        # Get attendance records
        records = attendance_repo.get_by_session(session_id)
        
        # Prepare data
        data = []
        for record in records:
            data.append({
                'Enrollment Number': record.student.enrollment_number,
                'Name': record.student.name,
                'Department': record.student.department,
                'Year': record.student.year,
                'Status': record.status.value,
                'Time': record.marked_at.strftime('%Y-%m-%d %H:%M:%S'),
                'Confidence': f'{record.similarity_score:.3f}' if record.similarity_score else 'N/A'
            })
        
        headers = ['Enrollment Number', 'Name', 'Department', 'Year', 'Status', 'Time', 'Confidence']
        filename = f'attendance_{session_obj.course_code}_{session_obj.session_date.strftime("%Y%m%d")}.csv'
        
        return generate_csv_response(data, filename, headers)


@attendance_bp.route('/analytics')
@login_required
def analytics():
    """Attendance analytics and reports."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        student_repo = StudentRepository(db_session)
        attendance_repo = AttendanceRepository(db_session)
        
        # Get all students
        students = student_repo.get_all(active_only=True)
        
        # Calculate attendance percentages
        student_stats = []
        for student in students:
            percentage = attendance_repo.get_student_attendance_percentage(student.id)
            student_stats.append({
                'student': student,
                'percentage': percentage,
                'total_sessions': len(attendance_repo.get_by_student(student.id))
            })
        
        # Sort by percentage (lowest first)
        student_stats.sort(key=lambda x: x['percentage'])
        
        # Department-wise statistics
        from collections import defaultdict
        dept_stats = defaultdict(lambda: {'total': 0, 'sum': 0})
        
        for stat in student_stats:
            dept = stat['student'].department
            dept_stats[dept]['total'] += 1
            dept_stats[dept]['sum'] += stat['percentage']
        
        dept_averages = {
            dept: data['sum'] / data['total'] if data['total'] > 0 else 0
            for dept, data in dept_stats.items()
        }
        
        return render_template(
            'attendance/analytics.html',
            student_stats=student_stats[:50],  # Top 50
            dept_averages=dept_averages
        )


@attendance_bp.route('/export-all')
@teacher_required
def export_all():
    """Export all attendance data to CSV."""
    db_manager = get_db_manager()
    
    # Get date range from query params
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    with db_manager.session_scope() as db_session:
        from database.models import Attendance, Student, AttendanceSession
        
        query = db_session.query(Attendance).join(Student).join(AttendanceSession)
        
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                end = datetime.strptime(end_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                query = query.filter(AttendanceSession.session_date.between(start, end))
            except ValueError:
                pass
        
        records = query.all()
        
        # Prepare data
        data = []
        for record in records:
            data.append({
                'Session': record.session.session_name,
                'Course': record.session.course_code,
                'Date': record.session.session_date.strftime('%Y-%m-%d'),
                'Enrollment Number': record.student.enrollment_number,
                'Name': record.student.name,
                'Department': record.student.department,
                'Status': record.status.value,
                'Time': record.marked_at.strftime('%H:%M:%S'),
                'Confidence': f'{record.similarity_score:.3f}' if record.similarity_score else 'N/A'
            })
        
        headers = ['Session', 'Course', 'Date', 'Enrollment Number', 'Name', 'Department', 'Status', 'Time', 'Confidence']
        filename = f'attendance_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        
        return generate_csv_response(data, filename, headers)