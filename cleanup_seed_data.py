"""
Cleanup script: removes seeded/fake sample data only.
Keeps all manually registered students (those NOT named 'Student N').
Also removes seeded attendance sessions and records linked to those students.
"""

from database.session import get_db_manager
from database.models import Student, Attendance, AttendanceSession
import re

def cleanup():
    db_manager = get_db_manager()

    with db_manager.session_scope() as session:
        # --- Identify seeded students ---
        # Seed script creates names like "Student 1" ... "Student 50"
        seeded_students = session.query(Student).filter(
            Student.name.op('REGEXP')(r'^Student \d+$')
        ).all()

        # SQLite doesn't support REGEXP by default via SQLAlchemy filter,
        # so do it in Python instead:
        all_students = session.query(Student).all()
        seeded_students = [
            s for s in all_students
            if re.match(r'^Student \d+$', s.name)
        ]

        if not seeded_students:
            print("No seeded students found. Nothing to delete.")
        else:
            print(f"Found {len(seeded_students)} seeded students to remove.")
            seeded_ids = {s.id for s in seeded_students}

            # Delete attendance records for seeded students
            deleted_records = session.query(Attendance).filter(
                Attendance.student_id.in_(seeded_ids)
            ).delete(synchronize_session=False)
            print(f"  Deleted {deleted_records} attendance records for seeded students.")

            # Delete the seeded students
            deleted_students = session.query(Student).filter(
                Student.id.in_(seeded_ids)
            ).delete(synchronize_session=False)
            print(f"  Deleted {deleted_students} seeded students.")

        # --- Remove seeded attendance sessions (created_by=1, named "<COURSE> - Lecture") ---
        seeded_sessions = session.query(AttendanceSession).filter(
            AttendanceSession.session_name.like('% - Lecture')
        ).all()

        if not seeded_sessions:
            print("No seeded sessions found.")
        else:
            seeded_session_ids = {s.id for s in seeded_sessions}
            print(f"Found {len(seeded_sessions)} seeded sessions to remove.")

            # Delete attendance records linked to those sessions
            deleted_att = session.query(Attendance).filter(
                Attendance.session_id.in_(seeded_session_ids)
            ).delete(synchronize_session=False)
            print(f"  Deleted {deleted_att} attendance records for seeded sessions.")

            # Delete the sessions
            deleted_sess = session.query(AttendanceSession).filter(
                AttendanceSession.id.in_(seeded_session_ids)
            ).delete(synchronize_session=False)
            print(f"  Deleted {deleted_sess} seeded sessions.")

        session.commit()

    print("\n✅ Cleanup complete. Only manually registered data remains.")

if __name__ == '__main__':
    cleanup()
