"""
SQLAlchemy ORM models for the Smart Attendance System.
Defines User, Student, Attendance, AttendanceSession, and SystemLog tables.
"""

from datetime import datetime, timezone
from typing import Optional, List
import json

from sqlalchemy import (
    Column, Integer, String, DateTime, Float, Boolean, 
    ForeignKey, Text, Enum as SQLEnum, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.ext.hybrid import hybrid_property
import enum

Base = declarative_base()


class UserRole(enum.Enum):
    """User role enumeration."""
    ADMIN = "admin"
    TEACHER = "teacher"
    VIEWER = "viewer"


class AttendanceStatus(enum.Enum):
    """Attendance status enumeration."""
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EXCUSED = "excused"


class LogLevel(enum.Enum):
    """System log level enumeration."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class User(Base):
    """
    User model for authentication and authorization.
    Supports role-based access control.
    """
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.TEACHER)
    
    # Profile information
    full_name = Column(String(100), nullable=True)
    subject = Column(String(100), nullable=True)  # Subject this teacher teaches
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, 
                       default=lambda: datetime.now(timezone.utc), 
                       onupdate=lambda: datetime.now(timezone.utc),
                       nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    created_sessions = relationship("AttendanceSession", back_populates="created_by_user")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', role='{self.role.value}')>"
    
    @hybrid_property
    def is_admin(self) -> bool:
        """Check if user is admin."""
        return self.role == UserRole.ADMIN
    
    @hybrid_property
    def is_teacher(self) -> bool:
        """Check if user is teacher or admin."""
        return self.role in (UserRole.ADMIN, UserRole.TEACHER)
    
    def to_dict(self, include_sensitive: bool = False) -> dict:
        """Convert to dictionary."""
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role.value,
            'full_name': self.full_name,
            'subject': self.subject,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
        
        if include_sensitive:
            data['password_hash'] = self.password_hash
        
        return data


class Student(Base):
    """
    Student model with face embedding storage.
    Each student can have multiple face embeddings for better accuracy.
    """
    __tablename__ = 'students'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    enrollment_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Personal information
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=True)
    phone = Column(String(20), nullable=True)
    
    # Academic information
    department = Column(String(100), nullable=False, index=True)
    program = Column(String(50), nullable=True)  # e.g., "B.Tech", "M.Tech"
    year = Column(Integer, nullable=True)  # Academic year
    semester = Column(Integer, nullable=True)
    
    # Face recognition data
    # Store embedding as JSON array for SQLite compatibility
    embedding_vector = Column(Text, nullable=True)  # JSON array of floats
    embedding_model = Column(String(50), nullable=True)  # e.g., "facenet", "arcface"
    embedding_updated_at = Column(DateTime, nullable=True)
    
    # Photo storage (optional - can store file path or base64)
    photo_path = Column(String(255), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, 
                       default=lambda: datetime.now(timezone.utc),
                       onupdate=lambda: datetime.now(timezone.utc),
                       nullable=False)
    
    # Relationships
    attendance_records = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_student_dept_year', 'department', 'year'),
    )
    
    def __repr__(self) -> str:
        return f"<Student(id={self.id}, name='{self.name}', enrollment='{self.enrollment_number}')>"
    
    def set_embedding(self, embedding: List[float], model: str = "facenet") -> None:
        """
        Store face embedding vector.
        
        Args:
            embedding: List of floats representing face embedding
            model: Name of the model used (facenet, arcface, etc.)
        """
        self.embedding_vector = json.dumps(embedding)
        self.embedding_model = model
        self.embedding_updated_at = datetime.now(timezone.utc)
    
    def get_embedding(self) -> Optional[List[float]]:
        """
        Retrieve face embedding vector.
        
        Returns:
            List of floats or None if not set
        """
        if self.embedding_vector:
            return json.loads(self.embedding_vector)
        return None
    
    @hybrid_property
    def has_embedding(self) -> bool:
        """Check if student has face embedding."""
        return self.embedding_vector is not None
    
    def to_dict(self, include_embedding: bool = False) -> dict:
        """Convert to dictionary."""
        data = {
            'id': self.id,
            'enrollment_number': self.enrollment_number,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'department': self.department,
            'program': self.program,
            'year': self.year,
            'semester': self.semester,
            'has_embedding': self.has_embedding,
            'embedding_model': self.embedding_model,
            'photo_path': self.photo_path,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }
        
        if include_embedding and self.embedding_vector:
            data['embedding'] = self.get_embedding()
        
        return data


class AttendanceSession(Base):
    """
    Attendance session model.
    Represents a class/lecture session for which attendance is being tracked.
    """
    __tablename__ = 'attendance_sessions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Session details
    session_name = Column(String(200), nullable=False)  # e.g., "CS101 - Lecture 5"
    course_code = Column(String(50), nullable=True, index=True)
    course_name = Column(String(200), nullable=True)
    
    # Department/class filter
    department = Column(String(100), nullable=True, index=True)
    year = Column(Integer, nullable=True)
    semester = Column(Integer, nullable=True)
    
    # Session timing
    session_date = Column(DateTime, nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    
    # Session status
    is_active = Column(Boolean, default=True, nullable=False)
    is_closed = Column(Boolean, default=False, nullable=False)
    
    # Created by
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # Metadata
    location = Column(String(100), nullable=True)  # Classroom/lab
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, 
                       default=lambda: datetime.now(timezone.utc),
                       onupdate=lambda: datetime.now(timezone.utc),
                       nullable=False)
    
    # Relationships
    attendance_records = relationship("Attendance", back_populates="session", cascade="all, delete-orphan")
    created_by_user = relationship("User", back_populates="created_sessions")
    
    # Indexes
    __table_args__ = (
        Index('idx_session_date_course', 'session_date', 'course_code'),
    )
    
    def __repr__(self) -> str:
        return f"<AttendanceSession(id={self.id}, name='{self.session_name}', date='{self.session_date}')>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'session_name': self.session_name,
            'course_code': self.course_code,
            'course_name': self.course_name,
            'department': self.department,
            'year': self.year,
            'semester': self.semester,
            'session_date': self.session_date.isoformat(),
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'is_active': self.is_active,
            'is_closed': self.is_closed,
            'created_by': self.created_by,
            'location': self.location,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }


class Attendance(Base):
    """
    Attendance record model.
    Tracks individual student attendance for specific sessions.
    Prevents duplicate attendance using unique constraint.
    """
    __tablename__ = 'attendance'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign keys
    student_id = Column(Integer, ForeignKey('students.id'), nullable=False, index=True)
    session_id = Column(Integer, ForeignKey('attendance_sessions.id'), nullable=False, index=True)
    
    # Attendance details
    status = Column(SQLEnum(AttendanceStatus), nullable=False, default=AttendanceStatus.PRESENT)
    
    # Face recognition metadata
    similarity_score = Column(Float, nullable=True)  # Confidence score (0-1)
    detection_method = Column(String(50), nullable=True)  # "auto" or "manual"
    
    # Timing
    marked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    
    # Optional metadata
    notes = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, 
                       default=lambda: datetime.now(timezone.utc),
                       onupdate=lambda: datetime.now(timezone.utc),
                       nullable=False)
    
    # Relationships
    student = relationship("Student", back_populates="attendance_records")
    session = relationship("AttendanceSession", back_populates="attendance_records")
    
    # Prevent duplicate attendance for same student in same session
    __table_args__ = (
        UniqueConstraint('student_id', 'session_id', name='unique_student_session'),
        Index('idx_attendance_session_student', 'session_id', 'student_id'),
        Index('idx_attendance_marked_at', 'marked_at'),
    )
    
    def __repr__(self) -> str:
        return f"<Attendance(id={self.id}, student_id={self.student_id}, session_id={self.session_id}, status='{self.status.value}')>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'student_id': self.student_id,
            'session_id': self.session_id,
            'status': self.status.value,
            'similarity_score': self.similarity_score,
            'detection_method': self.detection_method,
            'marked_at': self.marked_at.isoformat(),
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }


class SystemLog(Base):
    """
    System log model for audit trail and debugging.
    Records system events, errors, and user actions.
    """
    __tablename__ = 'system_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Log details
    level = Column(SQLEnum(LogLevel), nullable=False, default=LogLevel.INFO, index=True)
    message = Column(Text, nullable=False)
    
    # Context
    module = Column(String(100), nullable=True)  # e.g., "auth", "attendance", "recognition"
    function = Column(String(100), nullable=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # Additional metadata (JSON)
    #metadata = Column(Text, nullable=True)  # JSON object with extra context
    log_metadata = Column("metadata", Text, nullable=True)
    # Network info
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    # Timestamp
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_log_level_timestamp', 'level', 'timestamp'),
        Index('idx_log_module_timestamp', 'module', 'timestamp'),
    )
    
    def __repr__(self) -> str:
        return f"<SystemLog(id={self.id}, level='{self.level.value}', module='{self.module}')>"
    
    def set_metadata(self, data: dict) -> None:
        """Store metadata as JSON."""
        self.log_metadata = json.dumps(data)
    
    def get_metadata(self) -> Optional[dict]:
        """Retrieve metadata from JSON."""
        if self.log_metadata:
            return json.loads(self.log_metadata)
        return None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'level': self.level.value,
            'message': self.message,
            'module': self.module,
            'function': self.function,
            'user_id': self.user_id,
            'metadata': self.get_metadata(),
            'timestamp': self.timestamp.isoformat()
        }