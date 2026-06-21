"""
Repository pattern for data access.
Provides clean API for database operations.
"""

from typing import List, Optional, Dict
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from database.models import (
    User, Student, Attendance, AttendanceSession,
    SystemLog, AttendanceStatus, LogLevel
)


class StudentRepository:
    """Repository for Student operations."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, **kwargs) -> Student:
        """Create a new student."""
        student = Student(**kwargs)
        self.session.add(student)
        self.session.commit()
        self.session.refresh(student)
        return student
    
    def get_by_id(self, student_id: int) -> Optional[Student]:
        """Get student by ID."""
        return self.session.query(Student).filter_by(id=student_id).first()
    
    def get_by_enrollment(self, enrollment_number: str) -> Optional[Student]:
        """Get student by enrollment number."""
        return self.session.query(Student).filter_by(enrollment_number=enrollment_number).first()
    
    def get_all(self, active_only: bool = True) -> List[Student]:
        """Get all students."""
        query = self.session.query(Student)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.all()
    
    def get_by_department(self, department: str, year: Optional[int] = None) -> List[Student]:
        """Get students by department and optionally year."""
        query = self.session.query(Student).filter_by(department=department, is_active=True)
        if year:
            query = query.filter_by(year=year)
        return query.all()
    
    def get_students_with_embeddings(self) -> List[Student]:
        """Get all students who have face embeddings."""
        return self.session.query(Student).filter(
            Student.embedding_vector.isnot(None),
            Student.is_active == True
        ).all()
    
    def update(self, student_id: int, **kwargs) -> Optional[Student]:
        """Update student information."""
        student = self.get_by_id(student_id)
        if student:
            for key, value in kwargs.items():
                setattr(student, key, value)
            self.session.commit()
            self.session.refresh(student)
        return student
    
    def delete(self, student_id: int) -> bool:
        """Delete student (soft delete by setting is_active=False)."""
        student = self.get_by_id(student_id)
        if student:
            student.is_active = False
            self.session.commit()
            return True
        return False
    
    def search(self, query: str) -> List[Student]:
        """Search students by name or enrollment number."""
        search_pattern = f"%{query}%"
        return self.session.query(Student).filter(
            and_(
                Student.is_active == True,
                or_(
                    Student.name.ilike(search_pattern),
                    Student.enrollment_number.ilike(search_pattern),
                    Student.email.ilike(search_pattern)
                )
            )
        ).all()


class AttendanceSessionRepository:
    """Repository for AttendanceSession operations."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, **kwargs) -> AttendanceSession:
        """Create a new attendance session."""
        att_session = AttendanceSession(**kwargs)
        self.session.add(att_session)
        self.session.commit()
        self.session.refresh(att_session)
        return att_session
    
    def get_by_id(self, session_id: int) -> Optional[AttendanceSession]:
        """Get session by ID."""
        return self.session.query(AttendanceSession).filter_by(id=session_id).first()
    
    def get_active_sessions(self) -> List[AttendanceSession]:
        """Get all active (not closed) sessions."""
        return self.session.query(AttendanceSession).filter_by(
            is_active=True,
            is_closed=False
        ).all()
    
    def get_by_date_range(self, start_date: datetime, end_date: datetime) -> List[AttendanceSession]:
        """Get sessions within date range."""
        return self.session.query(AttendanceSession).filter(
            AttendanceSession.session_date.between(start_date, end_date)
        ).all()
    
    def get_by_course(self, course_code: str) -> List[AttendanceSession]:
        """Get sessions for a specific course."""
        return self.session.query(AttendanceSession).filter_by(course_code=course_code).all()
    
    def close_session(self, session_id: int) -> bool:
        """Close an attendance session."""
        att_session = self.get_by_id(session_id)
        if att_session:
            att_session.is_closed = True
            att_session.end_time = datetime.now(timezone.utc)
            self.session.commit()
            return True
        return False


class AttendanceRepository:
    """Repository for Attendance operations."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def mark_attendance(self,
                       student_id: int,
                       session_id: int,
                       status: AttendanceStatus = AttendanceStatus.PRESENT,
                       similarity_score: Optional[float] = None,
                       detection_method: str = "auto") -> tuple[bool, Optional[Attendance], str]:
        """
        Mark attendance for a student in a session.
        Prevents duplicate attendance.
        
        Returns:
            Tuple of (success, attendance_record, message)
        """
        try:
            # Check for existing attendance
            existing = self.session.query(Attendance).filter_by(
                student_id=student_id,
                session_id=session_id
            ).first()
            
            if existing:
                return False, None, "Attendance already marked for this session"
            
            # Create attendance record
            attendance = Attendance(
                student_id=student_id,
                session_id=session_id,
                status=status,
                similarity_score=similarity_score,
                detection_method=detection_method,
                marked_at=datetime.now(timezone.utc)
            )
            
            self.session.add(attendance)
            self.session.commit()
            self.session.refresh(attendance)
            
            return True, attendance, "Attendance marked successfully"
            
        except Exception as e:
            self.session.rollback()
            return False, None, f"Failed to mark attendance: {str(e)}"
    
    def get_by_session(self, session_id: int) -> List[Attendance]:
        """Get all attendance records for a session."""
        return self.session.query(Attendance).filter_by(session_id=session_id).all()
    
    def get_by_student(self, student_id: int) -> List[Attendance]:
        """Get all attendance records for a student."""
        return self.session.query(Attendance).filter_by(student_id=student_id).all()
    
    def get_student_attendance_percentage(self, student_id: int) -> float:
        """Calculate attendance percentage for a student."""
        total = self.session.query(func.count(Attendance.id)).filter_by(
            student_id=student_id
        ).scalar()
        
        if total == 0:
            return 0.0
        
        present = self.session.query(func.count(Attendance.id)).filter_by(
            student_id=student_id,
            status=AttendanceStatus.PRESENT
        ).scalar()
        
        return (present / total) * 100.0
    
    def update_status(self, attendance_id: int, status: AttendanceStatus) -> bool:
        """Update attendance status."""
        attendance = self.session.query(Attendance).filter_by(id=attendance_id).first()
        if attendance:
            attendance.status = status
            self.session.commit()
            return True
        return False


class SystemLogRepository:
    """Repository for SystemLog operations."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def log(self,
            level: LogLevel,
            message: str,
            module: Optional[str] = None,
            function: Optional[str] = None,
            user_id: Optional[int] = None,
            metadata: Optional[dict] = None) -> SystemLog:
        """Create a system log entry."""
        log_entry = SystemLog(
            level=level,
            message=message,
            module=module,
            function=function,
            user_id=user_id
        )
        
        if metadata:
            log_entry.set_metadata(metadata)
        
        self.session.add(log_entry)
        self.session.commit()
        return log_entry
    
    def get_recent_logs(self, limit: int = 100) -> List[SystemLog]:
        """Get recent log entries."""
        return self.session.query(SystemLog).order_by(
            SystemLog.timestamp.desc()
        ).limit(limit).all()
    
    def get_by_level(self, level: LogLevel, limit: int = 100) -> List[SystemLog]:
        """Get logs by level."""
        return self.session.query(SystemLog).filter_by(level=level).order_by(
            SystemLog.timestamp.desc()
        ).limit(limit).all()