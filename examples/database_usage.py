"""
Examples demonstrating database usage.
Shows common operations for users, students, and attendance.
"""

from datetime import datetime, timedelta, timezone
import numpy as np

from database.session import init_database
from database.auth import AuthenticationService, RoleChecker
from database.repositories import (
    StudentRepository, AttendanceSessionRepository, AttendanceRepository
)
from database.models import UserRole, AttendanceStatus


def example_user_management():
    """Example: User registration and authentication."""
    print("\n" + "=" * 60)
    print("Example 1: User Management")
    print("=" * 60)
    
    db_manager = init_database()
    
    with db_manager.session_scope() as session:
        auth = AuthenticationService(session)
        
        # Register a new user
        print("\n1. Registering new user...")
        success, user, message = auth.register_user(
            username='john_doe',
            password='secure_password_123',
            email='john@example.com',
            role=UserRole.TEACHER,
            full_name='John Doe'
        )
        print(f"   {message}")
        if success:
            print(f"   User ID: {user.id}")
        
        # Login
        print("\n2. Attempting login...")
        success, user, message = auth.login('john_doe', 'secure_password_123')
        print(f"   {message}")
        if success:
            print(f"   Welcome, {user.full_name}!")
            print(f"   Role: {user.role.value}")
            print(f"   Last login: {user.last_login}")
        
        # Check permissions
        print("\n3. Checking permissions...")
        print(f"   Can create sessions: {RoleChecker.can_create_session(user)}")
        print(f"   Is admin: {RoleChecker.require_admin(user)}")


def example_student_management():
    """Example: Student CRUD operations and embedding storage."""
    print("\n" + "=" * 60)
    print("Example 2: Student Management")
    print("=" * 60)
    
    db_manager = init_database()
    
    with db_manager.session_scope() as session:
        student_repo = StudentRepository(session)
        
        # Create student
        print("\n1. Creating new student...")
    existing = student_repo.get_by_enrollment('2024CS0001')

    if existing:
     student = existing
     print(f"   Student already exists: {student.name} ({student.enrollment_number})")
    else:
      student = student_repo.create(
        enrollment_number='2024CS0001',
        name='Alice Johnson',
        email='alice@university.edu',
        phone='+1234567890',
        department='Computer Science',
        program='B.Tech',
        year=2,
        semester=3
    )
    print(f"   Created student: {student.name} ({student.enrollment_number})")

        
        # Store face embedding
    print("\n2. Storing face embedding...")
        # Simulate 512-dim embedding from FaceNet
    fake_embedding = np.random.rand(512).tolist()
    student.set_embedding(fake_embedding, model='facenet')
    session.commit()
    print(f"   Embedding stored (model: {student.embedding_model})")
    print(f"   Embedding dimension: {len(student.get_embedding())}")
        
        # Retrieve student
    print("\n3. Retrieving student...")
    retrieved = student_repo.get_by_enrollment('2024CS0001')
    print(f"   Found: {retrieved.name}")
    print(f"   Department: {retrieved.department}")
    print(f"   Has embedding: {retrieved.has_embedding}")
        
        # Search students
    print("\n4. Searching students...")
    results = student_repo.search('alice')
    print(f"   Found {len(results)} student(s)")
    for s in results:
            print(f"   - {s.name} ({s.enrollment_number})")
        
        # Get students by department
    print("\n5. Getting CS students...")
    cs_students = student_repo.get_by_department('Computer Science', year=2)
    print(f"   Found {len(cs_students)} 2nd year CS students")


def example_attendance_workflow():
    """Example: Complete attendance workflow."""
    print("\n" + "=" * 60)
    print("Example 3: Attendance Workflow")
    print("=" * 60)
    
    db_manager = init_database()
    
    with db_manager.session_scope() as session:
        student_repo = StudentRepository(session)
        session_repo = AttendanceSessionRepository(session)
        attendance_repo = AttendanceRepository(session)
        auth = AuthenticationService(session)
        
        # Create teacher user
        success, teacher, msg = auth.register_user(
            username='teacher_demo',
            password='demo123',
            email='teacher_demo@example.com',
            role=UserRole.TEACHER
        )
        if not success:
    # User already exists → fetch it
          success, teacher, _ = auth.login('teacher_demo', 'demo123')

        if not teacher:
           raise RuntimeError("Failed to obtain teacher user for attendance workflow")
        # Create students
        students = []
        for i in range(1, 6):
            existing = student_repo.get_by_enrollment(f'2024CS10{i:02d}')
            if existing:
                student = existing
            else:
                student = student_repo.create(
                enrollment_number=f'2024CS10{i:02d}',
                name=f'Student {i}',
                email=f'student{i}@university.edu',
                department='Computer Science',
                year=2,
                semester=3
            )
            students.append(student)
        
        print(f"\n1. Created {len(students)} students")
        
        # Create attendance session
        print("\n2. Creating attendance session...")
        now = datetime.now(timezone.utc)
        att_session = session_repo.create(
            session_name='CS101 - Lecture 10',
            course_code='CS101',
            course_name='Introduction to Programming',
            department='Computer Science',
            year=2,
            semester=3,
            session_date=now,
            start_time=now,
            end_time=now + timedelta(hours=1),
            created_by=teacher.id,
            location='Room 301'
        )
        print(f"   Session created: {att_session.session_name}")
        print(f"   Session ID: {att_session.id}")
        
        # Mark attendance for students
        print("\n3. Marking attendance...")
        for student in students[:4]:  # Mark 4 out of 5 present
            success, record, message = attendance_repo.mark_attendance(
                student_id=student.id,
                session_id=att_session.id,
                status=AttendanceStatus.PRESENT,
                similarity_score=0.85 + (0.1 * np.random.rand()),  # Random score 0.85-0.95
                detection_method='auto'
            )
            if success:
                print(f"   ✓ Marked present: {student.name} (score: {record.similarity_score:.3f})")
        
        # Try to mark duplicate (should fail)
        print("\n4. Testing duplicate prevention...")
        success, _, message = attendance_repo.mark_attendance(
            student_id=students[0].id,
            session_id=att_session.id,
            status=AttendanceStatus.PRESENT
        )
        print(f"   {message}")
        
        # Get session attendance
        print("\n5. Retrieving session attendance...")
        records = attendance_repo.get_by_session(att_session.id)
        print(f"   Total attendance: {len(records)}/{len(students)}")
        
        # Calculate attendance percentage
        print("\n6. Calculating attendance percentage...")
        for student in students:
            percentage = attendance_repo.get_student_attendance_percentage(student.id)
            print(f"   {student.name}: {percentage:.1f}%")
        
        # Close session
        print("\n7. Closing session...")
        session_repo.close_session(att_session.id)
        print(f"   Session closed")


def example_embedding_matching():
    """Example: Storing and matching face embeddings."""
    print("\n" + "=" * 60)
    print("Example 4: Face Embedding Storage and Matching")
    print("=" * 60)
    
    db_manager = init_database()
    
    with db_manager.session_scope() as session:
        student_repo = StudentRepository(session)
        
        # Create students with embeddings
        print("\n1. Creating student database with embeddings...")
        embedding_db = {}
        
        for i in range(1, 6):
            enroll = f'2024CS10{i:02d}'
            existing = student_repo.get_by_enrollment(enroll)

            if existing:
              student = session.merge(existing) 
              print(f"   Student already exists: {student.name} ({student.enrollment_number})")
            else:
               student = student_repo.create(
               enrollment_number=enroll,
               name=f'Student {i}',
               email=f'student{i}@test.edu',
               department='Computer Science'
        )
               print(f"   Created student: {student.name} ({student.enrollment_number})")

    # Ensure embedding exists (idempotent too)
            if not student.has_embedding:
               embedding = np.random.rand(512).tolist()
               student.set_embedding(embedding, model='facenet')
               session.commit()
               print(f"   Stored embedding for {student.name}")
               emb_vec=embedding
            else:
               emb_vec=student.get_embedding()
               print(f"   Embedding already exists for {student.name}")

            
        embedding_db[student.enrollment_number] = np.array(emb_vec)
        print(f"   Stored embedding for {student.name}")
        
        # Simulate face recognition
        print("\n2. Simulating face recognition...")
        
        # Get all students with embeddings
        students_with_embeddings = student_repo.get_students_with_embeddings()
        print(f"   Found {len(students_with_embeddings)} students with embeddings")
        
        # Simulate matching a captured face
        print("\n3. Matching captured face against database...")
        
        # Use first student's embedding as "captured" face
        captured_embedding = np.array(students_with_embeddings[0].get_embedding())
        print(f"   Captured face (simulated)")
        
        # Find best match
        best_match = None
        best_similarity = -1
        
        for student in students_with_embeddings:
            stored_embedding = np.array(student.get_embedding())
            
            # Cosine similarity
            similarity = np.dot(captured_embedding, stored_embedding) / (
                np.linalg.norm(captured_embedding) * np.linalg.norm(stored_embedding)
            )
            
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = student
        
        print(f"\n   Best match: {best_match.name}")
        print(f"   Similarity score: {best_similarity:.4f}")
        print(f"   Enrollment: {best_match.enrollment_number}")


if __name__ == '__main__':
    print("=" * 60)
    print("Database Usage Examples")
    print("=" * 60)
    
    # Run examples
    example_user_management()
    example_student_management()
    example_attendance_workflow()
    example_embedding_matching()
    
    print("\n" + "=" * 60)
    print("✓ All examples completed!")
    print("=" * 60)