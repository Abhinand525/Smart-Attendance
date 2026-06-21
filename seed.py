
"""
Database seeding script for development and testing.
Creates sample users, students, and attendance data.
"""

from datetime import datetime, timedelta, timezone
import random
from database.session import get_db_manager, init_database
from database.session import get_db_manager
from database.models import UserRole, AttendanceStatus
from database.auth import AuthenticationService
from database.repositories import (
    StudentRepository, AttendanceSessionRepository, AttendanceRepository
)


def seed_users(db_manager):
    """Seed sample users."""
    print("\n[Seed] Creating users...")
    
    with db_manager.session_scope() as session:
        auth_service = AuthenticationService(session)
        
        users_data = [
            {
                'username': 'admin',
                'password': 'admin123',
                'email': 'admin@attendance.com',
                'role': UserRole.ADMIN,
                'full_name': 'System Administrator'
            },
            {
                'username': 'teacher1',
                'password': 'teacher123',
                'email': 'teacher1@attendance.com',
                'role': UserRole.TEACHER,
                'full_name': 'Dr. John Smith'
            },
            {
                'username': 'teacher2',
                'password': 'teacher123',
                'email': 'teacher2@attendance.com',
                'role': UserRole.TEACHER,
                'full_name': 'Prof. Sarah Johnson'
            },
            {
                'username': 'viewer',
                'password': 'viewer123',
                'email': 'viewer@attendance.com',
                'role': UserRole.VIEWER,
                'full_name': 'Report Viewer'
            }
        ]
        
        for user_data in users_data:
            success, user, message = auth_service.register_user(**user_data)
            if success:
                print(f"  ✓ Created user: {user.username} ({user.role.value})")
            else:
                existing = auth_service.get_user_by_username(user_data["username"])
                if existing:
                 auth_service.update_password(existing.id, user_data["password"])
                 print(f"  ↻ Reset password for existing user: {existing.username}")
        else:
            print(f"  ✗ Failed to create {user_data['username']}: {message}")
               # print(f"  ✗ Failed to create {user_data['username']}: {message}")


def seed_students(db_manager):
    """Seed sample students."""
    print("\n[Seed] Creating students...")
    
    departments = ['Computer Science', 'Electronics', 'Mechanical', 'Civil']
    programs = ['B.Tech', 'M.Tech']
    
    with db_manager.session_scope() as session:
        student_repo = StudentRepository(session)
        
        # Create 50 sample students
        for i in range(1, 51):
            dept = random.choice(departments)
            program = random.choice(programs)
            year = random.randint(1, 4)
            semester = (year - 1) * 2 + random.randint(1, 2)
            
            student = student_repo.create(
                enrollment_number=f"2024{dept[:2].upper()}{i:04d}",
                name=f"Student {i}",
                email=f"student{i}@university.edu",
                phone=f"+1234567{i:04d}",
                department=dept,
                program=program,
                year=year,
                semester=semester,
                is_active=True
            )
            
            # Simulate some students having embeddings (70%)
            if random.random() < 0.7:
                # Fake embedding (512-dim random vector)
                fake_embedding = [random.random() for _ in range(512)]
                student.set_embedding(fake_embedding, model="facenet")
            
            if i % 10 == 0:
                print(f"  Created {i} students...")
        
        print(f"  ✓ Created 50 students")


def seed_attendance_sessions(db_manager):
    """Seed sample attendance sessions."""
    print("\n[Seed] Creating attendance sessions...")
    
    courses = [
        ('CS101', 'Introduction to Programming'),
        ('CS201', 'Data Structures'),
        ('CS301', 'Database Systems'),
        ('EE101', 'Circuit Theory'),
        ('ME101', 'Engineering Mechanics')
    ]
    
    with db_manager.session_scope() as session:
        session_repo = AttendanceSessionRepository(session)
        
        # Create sessions for the past 7 days
        for day_offset in range(7):
            session_date = datetime.now(timezone.utc) - timedelta(days=day_offset)
            
            for course_code, course_name in courses:
                # 2 sessions per day per course
                for time_slot in [9, 14]:  # 9 AM and 2 PM
                    start_time = session_date.replace(hour=time_slot, minute=0, second=0)
                    end_time = start_time + timedelta(hours=1)
                    
                    att_session = session_repo.create(
                        session_name=f"{course_code} - Lecture",
                        course_code=course_code,
                        course_name=course_name,
                        department='Computer Science' if course_code.startswith('CS') else 'Electronics',
                        year=int(course_code[-3]) if course_code[-3].isdigit() else 1,
                        semester=1,
                        session_date=start_time,
                        start_time=start_time,
                        end_time=end_time,
                        is_active=day_offset > 0,  # Only today's sessions are active
                        is_closed=day_offset > 0,   # Past sessions are closed
                        created_by=1,  # Admin user
                        location=f"Room {random.randint(101, 110)}"
                    )
        
        print(f"  ✓ Created {7 * len(courses) * 2} attendance sessions")


def seed_attendance_records(db_manager):
    """Seed sample attendance records."""
    print("\n[Seed] Creating attendance records...")
    
    with db_manager.session_scope() as session:
        student_repo = StudentRepository(session)
        session_repo = AttendanceSessionRepository(session)
        attendance_repo = AttendanceRepository(session)
        
        students = student_repo.get_all()
        sessions = session_repo.get_by_date_range(
            datetime.now(timezone.utc) - timedelta(days=7),
            datetime.now(timezone.utc)
        )
        
        total_records = 0
        
        for att_session in sessions:
            # Random attendance rate (70-95%)
            attendance_rate = random.uniform(0.7, 0.95)
            
            for student in students:
                # Randomly mark attendance based on rate
                if random.random() < attendance_rate:
                    # Random similarity score (0.6-0.99)
                    similarity = random.uniform(0.6, 0.99)
                    
                    success, _, _ = attendance_repo.mark_attendance(
                        student_id=student.id,
                        session_id=att_session.id,
                        status=AttendanceStatus.PRESENT,
                        similarity_score=similarity,
                        detection_method="auto"
                    )
                    
                    if success:
                        total_records += 1
        
        print(f"  ✓ Created {total_records} attendance records")


def seed_database():
    """Main seeding function."""
    print("=" * 60)
    print("Database Seeding Script")
    print("=" * 60)
    
    # Initialize database
    db_manager = init_database()
    
    # Seed data
    seed_users(db_manager)
    seed_students(db_manager)
    seed_attendance_sessions(db_manager)
    seed_attendance_records(db_manager)
    
    print("\n" + "=" * 60)
    print("✓ Database seeding completed successfully!")
    print("=" * 60)
    
    print("\n📝 Sample Credentials:")
    print("  Admin:    username='admin'    password='admin123'")
    print("  Teacher:  username='teacher1' password='teacher123'")
    print("  Viewer:   username='viewer'   password='viewer123'")


if __name__ == '__main__':
    seed_database()