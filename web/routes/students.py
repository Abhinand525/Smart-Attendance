"""
Student management routes.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for
from web.utils.decorators import login_required, teacher_required
from database.session import get_db_manager
from database.repositories import StudentRepository

students_bp = Blueprint('students', __name__, url_prefix='/students')


@students_bp.route('/')
@login_required
def list_students():
    """List all students."""
    db_manager = get_db_manager()
    
    # Get filter parameters
    department = request.args.get('department', '')
    year = request.args.get('year', type=int)
    search = request.args.get('search', '')
    
    with db_manager.session_scope() as db_session:
        student_repo = StudentRepository(db_session)
        
        if search:
            students = student_repo.search(search)
        elif department:
            students = student_repo.get_by_department(department, year)
        else:
            students = student_repo.get_all(active_only=True)
        
        # Get unique departments for filter
        all_students = student_repo.get_all(active_only=True)
        departments = sorted(set(s.department for s in all_students if s.department))
        
        return render_template(
            'students/list.html',
            students=students,
            departments=departments,
            selected_department=department,
            selected_year=year,
            search_query=search
        )


@students_bp.route('/<int:student_id>')
@login_required
def student_detail(student_id):
    """View student details."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        student_repo = StudentRepository(db_session)
        student = student_repo.get_by_id(student_id)
        
        if not student:
            flash('Student not found.', 'danger')
            return redirect(url_for('students.list_students'))
        
        # Get attendance records
        from database.repositories import AttendanceRepository
        attendance_repo = AttendanceRepository(db_session)
        
        attendance_records = attendance_repo.get_by_student(student_id)
        attendance_percentage = attendance_repo.get_student_attendance_percentage(student_id)
        
        return render_template(
            'students/detail.html',
            student=student,
            attendance_records=attendance_records,
            attendance_percentage=attendance_percentage
        )