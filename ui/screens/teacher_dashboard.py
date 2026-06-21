"""
Teacher dashboard screen for attendance marking.
"""

import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
import numpy as np
from threading import Thread
import time

from ui.styles import COLORS, FONTS
from ui.components.video_frame import VideoFrame
from ui.components.message_box import show_error, show_success, ask_yes_no
from ui.components.change_password_dialog import ChangePasswordDialog
from core.camera import ThreadedCamera, CameraConfig
from core.detector import FaceDetectorFactory
from core.recognizer import FaceRecognizerFactory
from core.matcher import FaceMatcher, DistanceMetric


class TeacherDashboard(ttk.Frame):
    """Teacher dashboard for attendance marking."""
    
    def __init__(self, parent, user, student_controller, attendance_controller):
        """
        Initialize teacher dashboard.
        
        Args:
            parent: Parent widget
            user: Logged in user
            student_controller: Student controller
            attendance_controller: Attendance controller
        """
        super().__init__(parent)
        
        self.user = user
        self.student_controller = student_controller
        self.attendance_controller = attendance_controller
        
        # CV components
        self.camera = None
        self.detector = None
        self.recognizer = None
        self.matcher = None
        self.camera_running = False
        
        # Session state
        self.current_session = None
        self.student_embeddings = {}
        self.marked_students = set()  # Set of student IDs already marked
        
        # Recognition state
        self.last_recognition_time = {}  # Cooldown to prevent duplicate marking
        
        self._create_widgets()
        self._initialize_cv_components()
        self._load_student_embeddings()
    
    def _initialize_cv_components(self):
        """Initialize computer vision components."""
        try:
            self.detector = FaceDetectorFactory.create('mtcnn')
            self.recognizer = FaceRecognizerFactory.create('facenet')
            self.matcher = FaceMatcher(metric=DistanceMetric.COSINE, threshold=0.6)
            print("[Teacher] CV components initialized")
        except Exception as e:
            show_error("Initialization Error", f"Failed to initialize CV components: {e}")
    
    def _load_student_embeddings(self):
        """Load student embeddings from database."""
        try:
            self.student_embeddings = self.student_controller.get_students_with_embeddings()
            print(f"[Teacher] Loaded {len(self.student_embeddings)} student embeddings")
        except Exception as e:
            show_error("Database Error", f"Failed to load student data: {e}")
    
    def _create_widgets(self):
        """Create dashboard widgets."""
        # Header
        header_frame = ttk.Frame(self, style='Card.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=20)
        
        ttk.Label(
            header_frame,
            text="Teacher Dashboard",
            style='Heading.TLabel'
        ).pack(side=tk.LEFT, padx=20, pady=10)

        # Right side: subject badge + change password + welcome
        right_frame = ttk.Frame(header_frame)
        right_frame.pack(side=tk.RIGHT, padx=20, pady=5)

        ttk.Button(
            right_frame,
            text="🚪 Logout",
            command=self._logout,
            style='Danger.TButton'
        ).pack(side=tk.RIGHT, padx=(10, 0))

        ttk.Button(
            right_frame,
            text="🔑 Change Password",
            command=self._open_change_password
        ).pack(side=tk.RIGHT, padx=(10, 0))

        subject = self.user.get('subject')
        if subject:
            ttk.Label(
                right_frame,
                text=f"📚 {subject}",
                font=FONTS['body_bold'],
                foreground=COLORS['primary']
            ).pack(side=tk.RIGHT, padx=(10, 0))

        ttk.Label(
            right_frame,
            text=f"Welcome, {self.user['full_name'] or self.user['username']}",
            style='Body.TLabel'
        ).pack(side=tk.RIGHT)
        
        # Main content — tabbed
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        # Tab 1: Live Session
        session_tab = ttk.Frame(self.notebook)
        self.notebook.add(session_tab, text="  \ud83d\udcf7 Live Session  ")
        # Top: session controls bar
        self._create_session_controls(session_tab)
        # Bottom: camera + attendance side by side
        bottom_frame = ttk.Frame(session_tab)
        bottom_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        bottom_frame.grid_columnconfigure(0, weight=3)
        bottom_frame.grid_columnconfigure(1, weight=2)
        bottom_frame.grid_rowconfigure(0, weight=1)
        self._create_camera_panel(bottom_frame)
        self._create_attendance_panel(bottom_frame)

        # Tab 2: Attendance Report
        report_tab = ttk.Frame(self.notebook)
        self.notebook.add(report_tab, text="  📊 Attendance Report  ")
        self._create_report_panel(report_tab)

    def _open_change_password(self):
        """Open the change password dialog for the teacher."""
        ChangePasswordDialog(self, self.attendance_controller.db_manager, self.user)

    def _logout(self):
        """Log out and return to login screen."""
        self.cleanup()
        self.winfo_toplevel()._logout()
    
    def _create_session_controls(self, parent):
        """Create the session controls bar at the top of the Live Session tab."""
        ctrl = ttk.Frame(parent, style='Card.TFrame')
        ctrl.pack(fill=tk.X, padx=10, pady=(10, 6))

        # Row 1: session name + course code
        row1 = ttk.Frame(ctrl)
        row1.pack(fill=tk.X, padx=15, pady=(10, 4))

        ttk.Label(row1, text="Session Name:", style='Body.TLabel').pack(side=tk.LEFT)
        self.session_name_entry = ttk.Entry(row1, width=22)
        self.session_name_entry.pack(side=tk.LEFT, padx=(6, 20))

        ttk.Label(row1, text="Course Code:", style='Body.TLabel').pack(side=tk.LEFT)
        self.course_code_entry = ttk.Entry(row1, width=14)
        self.course_code_entry.pack(side=tk.LEFT, padx=(6, 20))

        ttk.Label(row1, text="Dept:", style='Body.TLabel').pack(side=tk.LEFT)
        self.department_var = tk.StringVar(value="Computer Science")
        ttk.Combobox(
            row1,
            textvariable=self.department_var,
            values=["Computer Science", "Electronics", "Mechanical", "Civil"],
            state='readonly',
            width=14
        ).pack(side=tk.LEFT, padx=(6, 20))

        ttk.Label(row1, text="Year:", style='Body.TLabel').pack(side=tk.LEFT)
        self.year_var = tk.IntVar(value=2)
        ttk.Spinbox(row1, from_=1, to=4, textvariable=self.year_var, width=4).pack(
            side=tk.LEFT, padx=(6, 0)
        )

        # Row 2: buttons + status
        row2 = ttk.Frame(ctrl)
        row2.pack(fill=tk.X, padx=15, pady=(4, 10))

        self.start_session_btn = ttk.Button(
            row2, text="\u25b6 Start Session",
            command=self._start_session, style='Success.TButton'
        )
        self.start_session_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_session_btn = ttk.Button(
            row2, text="\u23f9 Stop Session",
            command=self._stop_session, state='disabled', style='Danger.TButton'
        )
        self.stop_session_btn.pack(side=tk.LEFT, padx=(0, 20))

        self.session_status_label = ttk.Label(
            row2, text="No active session",
            style='Body.TLabel', foreground=COLORS['text_secondary']
        )
        self.session_status_label.pack(side=tk.LEFT)

    def _create_camera_panel(self, parent):
        """Create camera panel (fits inside the bottom split view)."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.grid(row=0, column=0, sticky='nsew', padx=(0, 6))

        ttk.Label(
            panel, text="Live Camera Feed",
            style='Subheading.TLabel'
        ).pack(padx=12, pady=(10, 4), anchor=tk.W)

        self.video_frame = VideoFrame(panel, width=480, height=340)
        self.video_frame.pack(padx=12, pady=(0, 6))

        self.recognition_status = ttk.Label(
            panel, text="",
            style='Body.TLabel', font=FONTS['body_bold']
        )
        self.recognition_status.pack(padx=12, pady=(0, 10))
    
    def _create_attendance_panel(self, parent):
        """Create attendance list panel."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.grid(row=0, column=1, sticky='nsew', padx=(10, 0))
        
        # Title
        ttk.Label(
            panel,
            text="Attendance Records",
            style='Subheading.TLabel'
        ).pack(padx=20, pady=(20, 10), anchor=tk.W)
        
        # Stats
        stats_frame = ttk.Frame(panel)
        stats_frame.pack(padx=20, pady=10, fill=tk.X)
        
        self.present_label = ttk.Label(
            stats_frame,
            text="Present: 0",
            style='Body.TLabel',
            foreground=COLORS['success']
        )
        self.present_label.pack(side=tk.LEFT, padx=(0, 20))
        
        self.total_label = ttk.Label(
            stats_frame,
            text="Total Students: 0",
            style='Body.TLabel'
        )
        self.total_label.pack(side=tk.LEFT)
        
        # Attendance list (Treeview)
        list_frame = ttk.Frame(panel)
        list_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Treeview
        self.attendance_tree = ttk.Treeview(
            list_frame,
            columns=('Name', 'Time', 'Score'),
            show='headings',
            yscrollcommand=scrollbar.set,
            style='Custom.Treeview'
        )
        
        self.attendance_tree.heading('Name', text='Student Name')
        self.attendance_tree.heading('Time', text='Time')
        self.attendance_tree.heading('Score', text='Confidence')
        
        self.attendance_tree.column('Name', width=150)
        self.attendance_tree.column('Time', width=80)
        self.attendance_tree.column('Score', width=80)
        
        self.attendance_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.attendance_tree.yview)
        
        # Refresh button
        ttk.Button(
            panel,
            text="🔄 Refresh List",
            command=self._refresh_attendance_list
        ).pack(padx=20, pady=(0, 20))

    def _create_report_panel(self, parent):
        """Create the Attendance Report panel with date+session search and CSV export."""
        # ── Top controls ──────────────────────────────────────────────────
        ctrl_frame = ttk.Frame(parent, style='Card.TFrame')
        ctrl_frame.pack(fill=tk.X, padx=20, pady=(20, 10))

        ttk.Label(
            ctrl_frame,
            text="Attendance Report",
            style='Subheading.TLabel'
        ).pack(anchor=tk.W, padx=20, pady=(12, 4))

        # Row 1: Date search
        row1 = ttk.Frame(ctrl_frame)
        row1.pack(fill=tk.X, padx=20, pady=(0, 6))

        ttk.Label(row1, text="Date (YYYY-MM-DD):", style='Body.TLabel').pack(side=tk.LEFT, padx=(0, 8))
        self.report_date_entry = ttk.Entry(row1, width=14)
        self.report_date_entry.pack(side=tk.LEFT)
        from datetime import date as _date
        self.report_date_entry.insert(0, _date.today().strftime("%Y-%m-%d"))

        ttk.Button(
            row1, text="🔍 Search Date",
            command=self._search_by_date,
            style='Primary.TButton'
        ).pack(side=tk.LEFT, padx=(10, 0))

        # Row 2: Session filter
        row2 = ttk.Frame(ctrl_frame)
        row2.pack(fill=tk.X, padx=20, pady=(0, 12))

        ttk.Label(row2, text="Session:", style='Body.TLabel').pack(side=tk.LEFT, padx=(0, 8))
        self.session_filter_var = tk.StringVar(value="All Sessions")
        self.session_combo = ttk.Combobox(
            row2, textvariable=self.session_filter_var,
            state='disabled', width=30
        )
        self.session_combo.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(
            row2, text="📋 Filter Session",
            command=self._search_report,
            style='Primary.TButton'
        ).pack(side=tk.LEFT, padx=(0, 10))

        self.download_csv_btn = ttk.Button(
            row2, text="⬇ Download CSV",
            command=self._download_csv,
            style='Success.TButton', state='disabled'
        )
        self.download_csv_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.report_summary_label = ttk.Label(row2, text="", style='Body.TLabel')
        self.report_summary_label.pack(side=tk.LEFT, padx=10)

        # ── Results treeview ─────────────────────────────────────────────
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        vsb = ttk.Scrollbar(tree_frame, orient='vertical')
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal')
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        cols = ('Enrollment', 'Name', 'Department', 'Year', 'Course Code', 'Session', 'Status', 'Time')
        self.report_tree = ttk.Treeview(
            tree_frame,
            columns=cols,
            show='headings',
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
            style='Custom.Treeview'
        )

        col_widths = [120, 160, 160, 50, 110, 200, 90, 90]
        for col, w in zip(cols, col_widths):
            self.report_tree.heading(col, text=col)
            self.report_tree.column(col, width=w, minwidth=60)

        # Tag colours for present / absent
        self.report_tree.tag_configure('present', foreground='#2ecc71')
        self.report_tree.tag_configure('absent',  foreground='#e74c3c')

        self.report_tree.pack(fill=tk.BOTH, expand=True)
        vsb.config(command=self.report_tree.yview)
        hsb.config(command=self.report_tree.xview)

        # Internal storage for current report data
        self._report_data = []

    # ─── Report helpers ───────────────────────────────────────────────────

    def _search_by_date(self):
        """Step 1: search by date, populate the session dropdown."""
        date_str = self.report_date_entry.get().strip()
        if not date_str:
            messagebox.showwarning("Input Required", "Please enter a date in YYYY-MM-DD format.")
            return

        sessions = self.attendance_controller.get_sessions_for_date(date_str)
        if not sessions:
            self.report_summary_label.config(text="No sessions found for this date.")
            self.session_combo.config(state='disabled')
            self.session_filter_var.set("All Sessions")
            for item in self.report_tree.get_children():
                self.report_tree.delete(item)
            self._report_data = []
            self.download_csv_btn.config(state='disabled')
            return

        # Populate dropdown
        options = ["All Sessions"] + [
            f"{s['session_name']} ({s['course_code']})" for s in sessions
        ]
        self._session_map = {f"{s['session_name']} ({s['course_code']})": s['session_name'] for s in sessions}
        self.session_combo['values'] = options
        self.session_combo.config(state='readonly')
        self.session_filter_var.set("All Sessions")
        self.report_summary_label.config(
            text=f"{len(sessions)} session(s) found — pick one or keep 'All Sessions', then click Filter."
        )
        # Auto-load all sessions immediately
        self._search_report()

    def _search_report(self):
        """Step 2: filter treeview results by the selected session."""
        date_str = self.report_date_entry.get().strip()
        if not date_str:
            messagebox.showwarning("Input Required", "Please enter a date in YYYY-MM-DD format.")
            return

        selected = self.session_filter_var.get()
        session_name = ""
        if selected and selected != "All Sessions" and hasattr(self, '_session_map'):
            session_name = self._session_map.get(selected, "")

        # Clear existing rows
        for item in self.report_tree.get_children():
            self.report_tree.delete(item)
        self._report_data = []
        self.download_csv_btn.config(state='disabled')
        self.report_summary_label.config(text="Searching…")

        rows = self.attendance_controller.get_attendance_for_date(date_str, session_name)

        if not rows:
            self.report_summary_label.config(text="No attendance records found for this date/session.")
            return

        present_count = 0
        absent_count = 0
        for row in rows:
            tag = 'present' if row['status'].lower() == 'present' else 'absent'
            self.report_tree.insert(
                '', 'end',
                values=(
                    row['enrollment_number'],
                    row['name'],
                    row['department'],
                    row['year'],
                    row['course_code'],
                    row['session_name'],
                    row['status'],
                    row['marked_at']
                ),
                tags=(tag,)
            )
            if tag == 'present':
                present_count += 1
            else:
                absent_count += 1

        self._report_data = rows
        self.report_summary_label.config(
            text=f"Total: {len(rows)}  |  ✅ Present: {present_count}  |  ❌ Absent: {absent_count}"
        )
        self.download_csv_btn.config(state='normal')


    def _download_csv(self):
        """Export current report data as a formatted CSV grouped by session,
        with students listed alphabetically under PRESENT and ABSENT headings."""
        if not self._report_data:
            messagebox.showinfo("No Data", "Please search for a date first.")
            return

        date_str = self.report_date_entry.get().strip()
        default_name = f"attendance_{date_str}.csv" if date_str else "attendance.csv"

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile=default_name,
            title="Save Attendance Report"
        )
        if not filepath:
            return  # User cancelled

        try:
            # Group rows by (session_name, course_code)
            from collections import defaultdict
            sessions = defaultdict(list)
            for row in self._report_data:
                key = (row['session_name'], row['course_code'])
                sessions[key].append(row)

            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                for (session_name, course_code), rows in sessions.items():
                    # Session header
                    writer.writerow([])
                    writer.writerow([f"Session: {session_name}", f"Course Code: {course_code}"])
                    writer.writerow(["No.", "Enrollment No.", "Name", "Department", "Year", "Time"])

                    # Split and sort alphabetically by name
                    present = sorted(
                        [r for r in rows if r['status'].lower() == 'present'],
                        key=lambda r: r['name'].lower()
                    )
                    absent = sorted(
                        [r for r in rows if r['status'].lower() != 'present'],
                        key=lambda r: r['name'].lower()
                    )

                    # PRESENT section
                    writer.writerow(["--- PRESENT ---"])
                    for i, r in enumerate(present, 1):
                        writer.writerow([
                            i, r['enrollment_number'], r['name'],
                            r['department'], r['year'], r['marked_at']
                        ])
                    if not present:
                        writer.writerow(["", "", "No students present", "", "", ""])

                    # ABSENT section
                    writer.writerow(["--- ABSENT ---"])
                    for i, r in enumerate(absent, 1):
                        writer.writerow([
                            i, r['enrollment_number'], r['name'],
                            r['department'], r['year'], ""
                        ])
                    if not absent:
                        writer.writerow(["", "", "No students absent", "", "", ""])

            messagebox.showinfo(
                "Saved",
                f"Attendance report saved to:\n{filepath}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save CSV:\n{e}")

    
    def _start_session(self):
        """Start attendance session."""
        session_name = self.session_name_entry.get().strip()
        course_code = self.course_code_entry.get().strip()
        
        if not session_name or not course_code:
            show_error("Validation Error", "Please enter session name and course code")
            return
        
        # Create session in database
        success, session, message = self.attendance_controller.create_session(
            session_name=session_name,
            course_code=course_code,
            department=self.department_var.get(),
            year=self.year_var.get(),
            created_by=self.user['id']
        )
        
        if not success:
            show_error("Session Error", message)
            return
        
        self.current_session = session
        self.marked_students.clear()
        
        # Start camera
        try:
            config = CameraConfig(source=0, width=640, height=480)
            self.camera = ThreadedCamera(config)
            
            if not self.camera.start():
                raise Exception("Failed to start camera")
            
            self.camera_running = True
            
            # Update UI
            self.start_session_btn.config(state='disabled')
            self.stop_session_btn.config(state='normal')
            self.session_status_label.config(
                text=f"✓ Session Active: {session_name}",
                foreground=COLORS['success']
            )
            
            # Update stats
            total_students = len(self.student_embeddings)
            self.total_label.config(text=f"Total Students: {total_students}")
            
            # Start recognition loop
            self._recognition_loop()
            
        except Exception as e:
            show_error("Camera Error", f"Failed to start camera: {e}")
            self.current_session = None
    
    def _stop_session(self):
        """Stop attendance session."""
        if not self.current_session:
            return
        
        if not ask_yes_no("Confirm", "Are you sure you want to stop the session?"):
            return
        
        # Close session in database
        success, message = self.attendance_controller.close_session(self.current_session['id'])
        
        if success:
            show_success("Session Stopped", f"Attendance marked for {len(self.marked_students)} students")
        
        # Stop camera
        self.camera_running = False
        if self.camera:
            self.camera.stop()
            self.camera = None
        
        self.video_frame.clear()
        
        # Reset UI
        self.current_session = None
        self.start_session_btn.config(state='normal')
        self.stop_session_btn.config(state='disabled')
        self.session_status_label.config(
            text="No active session",
            foreground=COLORS['text_secondary']
        )
        self.recognition_status.config(text="")
    
    def _recognition_loop(self):
        """Main recognition loop."""
        if not self.camera_running or not self.current_session:
            return
        
        ret, frame = self.camera.read()
        
        if ret and frame is not None:
            # Detect faces
            detections = self.detector.detect(frame, min_confidence=0.9)
            
            display_frame = frame.copy()
            current_time = time.time()
            
            for detection in detections:
                x1, y1, x2, y2 = detection.bbox
                face_crop = frame[y1:y2, x1:x2]
                
                if face_crop.size == 0:
                    continue
                
                try:
                    # Generate embedding
                    query_embedding = self.recognizer.generate_embedding(face_crop)
                    
                    # Match against database
                    best_match = None
                    best_score = 0
                    best_enrollment = None
                    
                    for enrollment, (student_id, stored_embedding) in self.student_embeddings.items():
                        match_result = self.matcher.match(query_embedding, stored_embedding)
                        
                        if match_result.is_match and match_result.similarity > best_score:
                            best_score = match_result.similarity
                            best_match = student_id
                            best_enrollment = enrollment
                    
                    # Draw bounding box
                    if best_match:
                        color = (0, 255, 0)  # Green for recognized
                        label = f"{best_enrollment} ({best_score:.2f})"
                        
                        # Mark attendance (with cooldown)
                        cooldown_key = f"{best_match}_{self.current_session['id']}"
                        if cooldown_key not in self.last_recognition_time or \
                           (current_time - self.last_recognition_time[cooldown_key]) > 3.0:
                            
                            if best_match not in self.marked_students:
                                success, _, msg = self.attendance_controller.mark_attendance(
                                    student_id=best_match,
                                    session_id=self.current_session['id'],
                                    similarity_score=best_score
                                )
                                
                                if success:
                                    self.marked_students.add(best_match)
                                    self._refresh_attendance_list()
                                    self.recognition_status.config(
                                        text=f"✓ Marked: {best_enrollment}",
                                        foreground=COLORS['success']
                                    )
                            
                            self.last_recognition_time[cooldown_key] = current_time
                    else:
                        color = (0, 0, 255)  # Red for unknown
                        label = "Unknown"
                    
                    cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(
                        display_frame,
                        label,
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        color,
                        2
                    )
                    
                except Exception as e:
                    print(f"Recognition error: {e}")
            
            self.video_frame.update_frame(display_frame)
        
        # Schedule next iteration
        self.after(100, self._recognition_loop)
    
    def _refresh_attendance_list(self):
        """Refresh attendance list."""
        if not self.current_session:
            return
        
        # Clear tree
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        
        # Get attendance records
        records = self.attendance_controller.get_session_attendance(self.current_session['id'])
        
        for record in records:
            time_str = record['marked_at'].strftime("%H:%M:%S")
            score_str = f"{record['similarity_score']:.2f}" if record['similarity_score'] else "N/A"
            
            self.attendance_tree.insert(
                '',
                'end',
                values=(record['student_name'], time_str, score_str)
            )
        
        # Update stats
        self.present_label.config(text=f"Present: {len(records)}")
    
    def cleanup(self):
        """Cleanup resources."""
        if self.current_session:
            self._stop_session()