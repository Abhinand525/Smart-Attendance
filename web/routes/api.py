"""
RESTful API endpoints.
"""

from flask import Blueprint, jsonify, request
from web.utils.decorators import login_required
from database.session import get_db_manager
from database.repositories import StudentRepository, AttendanceRepository

api_bp = Blueprint('api', __name__)


@api_bp.route('/students')
@login_required
def get_students():
    """Get all students (JSON)."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        student_repo = StudentRepository(db_session)
        students = student_repo.get_all(active_only=True)
        
        return jsonify({
            'success': True,
            'count': len(students),
            'students': [s.to_dict() for s in students]
        })


@api_bp.route('/students/<int:student_id>/attendance')
@login_required
def get_student_attendance(student_id):
    """Get student attendance records (JSON)."""
    db_manager = get_db_manager()
    
    with db_manager.session_scope() as db_session:
        attendance_repo = AttendanceRepository(db_session)
        
        records = attendance_repo.get_by_student(student_id)
        percentage = attendance_repo.get_student_attendance_percentage(student_id)
        
        return jsonify({
            'success': True,
            'student_id': student_id,
            'total_records': len(records),
            'attendance_percentage': percentage,
            'records': [r.to_dict() for r in records]
        })