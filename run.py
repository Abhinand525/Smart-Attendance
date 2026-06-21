"""
Unified entry point for Smart Attendance System.
Supports both desktop and web modes.
"""

import sys
import argparse
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_web(host='127.0.0.1', port=5000, debug=False):
    """Run Flask web application."""
    print("=" * 60)
    print("Smart Attendance System - Web Dashboard")
    print("=" * 60)
    
    from database.session import init_database
    from web.app import create_app
    
    # Initialize database
    print("\n[Init] Initializing database...")
    init_database()
    print("[Init] Database initialized")
    
    # Create Flask app
    app = create_app()
    
    print(f"\n[Web] Starting web server on http://{host}:{port}")
    print("[Web] Press Ctrl+C to stop")
    print("\n" + "=" * 60)
    print("Login Credentials (from seed data):")
    print("  Admin:   username='admin'    password='admin123'")
    print("  Teacher: username='teacher1' password='teacher123'")
    print("=" * 60 + "\n")
    
    # Run Flask app
    app.run(host=host, port=port, debug=debug)


def run_desktop():
    """Run Tkinter desktop application."""
    print("=" * 60)
    print("Smart Attendance System - Desktop Client")
    print("=" * 60)
    
    from database.session import init_database
    from ui.app import AttendanceApp
    
    # Initialize database
    print("\n[Init] Initializing database...")
    init_database()
    print("[Init] Database initialized")
    
    # Create and run application
    print("[Init] Starting desktop application...\n")
    app = AttendanceApp()
    app.run()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Smart Attendance System')
    
    parser.add_argument(
        '--web',
        action='store_true',
        help='Run web dashboard (Flask)'
    )
    
    parser.add_argument(
        '--desktop',
        action='store_true',
        help='Run desktop client (Tkinter)'
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default='127.0.0.1',
        help='Web server host (default: 127.0.0.1)'
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=5000,
        help='Web server port (default: 5000)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Run Flask in debug mode'
    )
    
    args = parser.parse_args()
    
    try:
        if args.web:
            run_web(host=args.host, port=args.port, debug=args.debug)
        elif args.desktop:
            run_desktop()
        else:
            # Default: show help
            parser.print_help()
            print("\nExamples:")
            print("  python run.py --web              # Run web dashboard")
            print("  python run.py --desktop          # Run desktop app")
            print("  python run.py --web --port 8000  # Run on custom port")
    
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