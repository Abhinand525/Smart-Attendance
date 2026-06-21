"""
Attendance management controller for UI.
"""

from typing import Tuple, Optional, List
from datetime import datetime, timezone, timedelta

from database.session import DatabaseManager
from database.repositories import (
    AttendanceSessionRepository,
    AttendanceRepository,
    StudentRepository
)
from database.models import AttendanceStatus, AttendanceSession, Attendance, Student


class AttendanceController:
    """Controller for attendance operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def create_session(self,
                      session_name: str,
                      course_code: str,
                      department: str,
                      year: int,
                      created_by: int) -> Tuple[bool, Optional[dict], str]:
        try:
            with self.db_manager.session_scope() as session:
                session_repo = AttendanceSessionRepository(session)
                
                now = datetime.now(timezone.utc)
                
                att_session = session_repo.create(
                    session_name=session_name,
                    course_code=course_code,
                    department=department,
                    year=year,
                    session_date=now,
                    start_time=now,
                    created_by=created_by,
                    is_active=True,
                    is_closed=False
                )
                
                session_dto = {
                    "id": att_session.id,
                    "session_name": att_session.session_name,
                    "course_code": att_session.course_code,
                    "department": att_session.department,
                    "year": att_session.year,
                    "start_time": att_session.start_time,
                    "is_active": att_session.is_active,
                    "is_closed": att_session.is_closed
                }
                
                return True, session_dto, "Session created successfully"
                
        except Exception as e:
            return False, None, f"Error creating session: {str(e)}"
    
    def close_session(self, session_id: int) -> Tuple[bool, str]:
        try:
            with self.db_manager.session_scope() as session:
                session_repo = AttendanceSessionRepository(session)
                success = session_repo.close_session(session_id)
                
                if success:
                    return True, "Session closed successfully"
                return False, "Session not found"
                    
        except Exception as e:
            return False, f"Error closing session: {str(e)}"
    
    def mark_attendance(self,
                       student_id: int,
                       session_id: int,
                       similarity_score: float) -> Tuple[bool, Optional[dict], str]:
        try:
            with self.db_manager.session_scope() as session:
                attendance_repo = AttendanceRepository(session)
                
                success, record, msg = attendance_repo.mark_attendance(
                    student_id=student_id,
                    session_id=session_id,
                    status=AttendanceStatus.PRESENT,
                    similarity_score=similarity_score,
                    detection_method='auto'
                )
                
                if not success:
                    return False, None, msg
                
                record_dto = {
                    "id": record.id,
                    "student_id": record.student_id,
                    "session_id": record.session_id,
                    "status": record.status.value,
                    "similarity_score": record.similarity_score,
                    "marked_at": record.marked_at
                }
                
                return True, record_dto, msg
                
        except Exception as e:
            return False, None, f"Error marking attendance: {str(e)}"
    
    def get_session_attendance(self, session_id: int) -> List[dict]:
        try:
            with self.db_manager.session_scope() as session:
                attendance_repo = AttendanceRepository(session)
                records = attendance_repo.get_by_session(session_id)
                
                return [
                    {
                        "id": r.id,
                        "student_id": r.student_id,
                        "student_name": r.student.name if r.student else "Unknown",
                        "status": r.status.value,
                        "similarity_score": r.similarity_score,
                        "marked_at": r.marked_at
                    }
                    for r in records
                ]
        except Exception as e:
            print(f"Error fetching attendance: {e}")
            return []

    def get_sessions_for_date(self, date_str: str) -> List[dict]:
        """
        Return a list of sessions that ran on the given date.
        Each dict has keys: id, session_name, course_code.
        """
        try:
            date = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        except ValueError:
            return []

        try:
            with self.db_manager.session_scope() as db:
                # Use naive datetimes — SQLite stores them without tzinfo
                start = date.replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=1)
                sessions = (
                    db.query(AttendanceSession)
                    .filter(
                        AttendanceSession.session_date >= start,
                        AttendanceSession.session_date < end
                    )
                    .order_by(AttendanceSession.session_date)
                    .all()
                )
                return [
                    {"id": s.id, "session_name": s.session_name, "course_code": s.course_code}
                    for s in sessions
                ]
        except Exception as e:
            print(f"Error fetching sessions for date: {e}")
            return []

    def get_attendance_for_date(self, date_str: str, session_name: str = "") -> List[dict]:
        """
        Get full attendance report for a given date (YYYY-MM-DD).
        Optionally filter by session_name (empty string = all sessions).
        Returns a list of dicts with present/absent status for every student
        in the sessions that ran on that date.

        Args:
            date_str: Date string in YYYY-MM-DD format
            session_name: Optional session name to filter by

        Returns:
            List of dicts with keys: enrollment_number, name, department,
            year, course_code, session_name, status, marked_at
        """
        try:
            date = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        except ValueError:
            return []

        try:
            with self.db_manager.session_scope() as db:
                # Use naive datetimes — SQLite stores them without tzinfo
                start = date.replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=1)

                session_query = db.query(AttendanceSession).filter(
                    AttendanceSession.session_date >= start,
                    AttendanceSession.session_date < end
                )

                # Optional session filter
                if session_name and session_name.strip():
                    session_query = session_query.filter(
                        AttendanceSession.session_name == session_name.strip()
                    )

                sessions = session_query.all()

                if not sessions:
                    return []

                rows = []

                for session in sessions:
                    # Get all active students (no dept/year filter — show full attendance)
                    all_students = db.query(Student).filter(
                        Student.is_active == True
                    ).all()

                    # Build a set of student IDs who are present in this session
                    present_records = {
                        r.student_id: r
                        for r in db.query(Attendance).filter(
                            Attendance.session_id == session.id
                        ).all()
                    }

                    for student in all_students:
                        if student.id in present_records:
                            record = present_records[student.id]
                            status = record.status.value.capitalize()
                            marked_at = record.marked_at.strftime("%H:%M:%S")
                        else:
                            status = "Absent"
                            marked_at = ""

                        rows.append({
                            "enrollment_number": student.enrollment_number,
                            "name": student.name,
                            "department": student.department or "",
                            "year": str(student.year) if student.year else "",
                            "course_code": session.course_code or "",
                            "session_name": session.session_name,
                            "status": status,
                            "marked_at": marked_at,
                        })

                return rows

        except Exception as e:
            print(f"Error fetching attendance for date: {e}")
            return []
