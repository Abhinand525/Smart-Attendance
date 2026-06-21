"""
Student management controller for UI.
"""

from typing import List, Optional, Tuple
import numpy as np

from database.session import DatabaseManager
from database.repositories import StudentRepository
from database.models import Student


class StudentController:
    """Controller for student operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize student controller.
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
    
    def register_student(self,
                        enrollment_number: str,
                        name: str,
                        email: str,
                        department: str,
                        year: int,
                        embedding: Optional[np.ndarray] = None) -> Tuple[bool, Optional[Student], str]:
        """
        Register a new student.
        
        Args:
            enrollment_number: Student enrollment number
            name: Student name
            email: Student email
            department: Department
            year: Academic year
            embedding: Face embedding vector
            
        Returns:
            Tuple of (success, student, message)
        """
        try:
            with self.db_manager.session_scope() as session:
                student_repo = StudentRepository(session)
                
                # Check if enrollment number exists
                existing = student_repo.get_by_enrollment(enrollment_number)
                if existing:
                    return False, None, "Enrollment number already exists"
                
                # Create student
                student = student_repo.create(
                    enrollment_number=enrollment_number,
                    name=name,
                    email=email,
                    department=department,
                    year=year
                )
                
                # Store embedding if provided
                if embedding is not None:
                    student.set_embedding(embedding.tolist(), model='facenet')
                    session.commit()
                
                return True, student, "Student registered successfully"
                
        except Exception as e:
            return False, None, f"Registration error: {str(e)}"
    
    def get_all_students(self) -> List[Student]:
        """Get all active students."""
        try:
            with self.db_manager.session_scope() as session:
                student_repo = StudentRepository(session)
                return student_repo.get_all(active_only=True)
        except Exception as e:
            print(f"Error fetching students: {e}")
            return []
    
    def get_students_with_embeddings(self) -> dict:
        """
        Get all students with embeddings as a dictionary.
        
        Returns:
            Dict of {enrollment_number: (student_id, embedding_array)}
        """
        try:
            with self.db_manager.session_scope() as session:
                student_repo = StudentRepository(session)
                students = student_repo.get_students_with_embeddings()
                
                embedding_dict = {}
                for student in students:
                    embedding = student.get_embedding()
                    if embedding:
                        embedding_dict[student.enrollment_number] = (
                            student.id,
                            np.array(embedding)
                        )
                
                return embedding_dict
                
        except Exception as e:
            print(f"Error fetching embeddings: {e}")
            return {}

    def delete_student(self, enrollment_number: str) -> Tuple[bool, str]:
        """
        Delete (deactivate) a student by enrollment number.

        Args:
            enrollment_number: Student enrollment number

        Returns:
            Tuple of (success, message)
        """
        try:
            with self.db_manager.session_scope() as session:
                student_repo = StudentRepository(session)
                student = student_repo.get_by_enrollment(enrollment_number)
                if not student:
                    return False, "Student not found"
                # Hard delete the student record
                session.delete(student)
                session.commit()
                return True, f"Student '{student.name}' deleted successfully"
        except Exception as e:
            return False, f"Delete error: {str(e)}"

    def get_all_students_list(self) -> list:
        """Get all students (active) as list of dicts for display."""
        try:
            with self.db_manager.session_scope() as session:
                student_repo = StudentRepository(session)
                students = student_repo.get_all(active_only=True)
                return [
                    {
                        "enrollment_number": s.enrollment_number,
                        "name": s.name,
                        "email": s.email or "",
                        "department": s.department or "",
                        "year": str(s.year) if s.year else "",
                    }
                    for s in students
                ]
        except Exception as e:
            print(f"Error listing students: {e}")
            return []