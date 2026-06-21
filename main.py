"""
Main entry point for the Smart Attendance System desktop application.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.session import init_database
from ui.app import AttendanceApp


def main():
    """Main entry point."""
    print("=" * 60)
    print("Smart Attendance System - Desktop Client")
    print("=" * 60)
    
    try:
        # Initialize database
        print("\n[Init] Initializing database...")
        db_manager = init_database()
        print("[Init] Database initialized")
        
        # Create and run application
        print("[Init] Starting application...\n")
        app = AttendanceApp()
        app.run()
        
    except KeyboardInterrupt:
        print("\n\n[Exit] Application terminated by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n[Error] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()