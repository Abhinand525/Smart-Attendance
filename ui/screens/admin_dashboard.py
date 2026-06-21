"""
Admin dashboard screen.
"""

import csv
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import cv2
from threading import Thread
import time

from ui.styles import COLORS, FONTS
from ui.components.video_frame import VideoFrame
from ui.components.message_box import show_error, show_success, ask_yes_no
from ui.components.manage_teachers_dialog import ManageTeachersDialog
from ui.components.change_password_dialog import ChangePasswordDialog
from core.camera import ThreadedCamera, CameraConfig
from core.detector import FaceDetectorFactory
from core.recognizer import FaceRecognizerFactory


class AdminDashboard(ttk.Frame):
    """Admin dashboard for student registration and system logs."""
    
    def __init__(self, parent, user, student_controller, db_manager, attendance_controller=None):
        """
        Initialize admin dashboard.

        Args:
            parent: Parent widget
            user: Logged in user
            student_controller: Student controller
            db_manager: Database manager
            attendance_controller: Attendance controller (optional for report tab)
        """
        super().__init__(parent)

        self.user = user
        self.student_controller = student_controller
        self.db_manager = db_manager
        self.attendance_controller = attendance_controller
        self._report_data = []
        
        # CV components
        self.camera = None
        self.detector = None
        self.recognizer = None
        self.camera_running = False
        
        # Current captured embedding
        self.captured_embedding = None
        
        self._create_widgets()
        self._initialize_cv_components()
    
    def _initialize_cv_components(self):
        """Initialize computer vision components."""
        try:
            self.detector = FaceDetectorFactory.create('mtcnn')
            self.recognizer = FaceRecognizerFactory.create('facenet')
            print("[Admin] CV components initialized")
        except Exception as e:
            show_error("Initialization Error", f"Failed to initialize CV components: {e}")
    
    def _create_widgets(self):
        """Create dashboard widgets."""
        # Header
        header_frame = ttk.Frame(self, style='Card.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=20)
        
        ttk.Label(
            header_frame,
            text="Admin Dashboard",
            style='Heading.TLabel'
        ).pack(side=tk.LEFT, padx=20, pady=10)

        # Right side: change password + welcome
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
        ttk.Label(
            right_frame,
            text=f"Welcome, {self.user['full_name'] or self.user['username']}",
            style='Body.TLabel'
        ).pack(side=tk.RIGHT)
        
        # Main content - Tabbed
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        # Tab 1: Student Registration
        reg_tab = ttk.Frame(self.notebook)
        self.notebook.add(reg_tab, text="  👤 Register Student  ")
        reg_content = ttk.Frame(reg_tab)
        reg_content.pack(fill=tk.BOTH, expand=True)
        self._create_registration_panel(reg_content)

        # Tab 2: System Logs
        logs_tab = ttk.Frame(self.notebook)
        self.notebook.add(logs_tab, text="  📝 System Logs  ")
        logs_content = ttk.Frame(logs_tab)
        logs_content.pack(fill=tk.BOTH, expand=True)
        self._create_logs_panel(logs_content)

        # Tab 3: Attendance Report
        report_tab = ttk.Frame(self.notebook)
        self.notebook.add(report_tab, text="  📊 Attendance Report  ")
        self._create_report_panel(report_tab)

        # Tab 4: Manage Students
        students_tab = ttk.Frame(self.notebook)
        self.notebook.add(students_tab, text="  🎓 Manage Students  ")
        self._create_students_tab(students_tab)

        # Tab 5: Manage Teachers
        teachers_tab = ttk.Frame(self.notebook)
        self.notebook.add(teachers_tab, text="  👨\u200d🏫 Manage Teachers  ")
        self._create_teachers_tab(teachers_tab)
    
    def _create_registration_panel(self, parent):
        """Create student registration panel."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        ttk.Label(
            panel,
            text="Register New Student",
            style='Subheading.TLabel'
        ).pack(padx=20, pady=(20, 10), anchor=tk.W)
        
        # Content Container (Grid for side-by-side layout)
        content_container = ttk.Frame(panel)
        content_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Left Column: Camera
        camera_col = ttk.Frame(content_container)
        camera_col.grid(row=0, column=0, sticky='n', padx=(0, 20))
        
        # Camera feed
        self.video_frame = VideoFrame(camera_col, width=400, height=300)
        self.video_frame.pack(pady=(0, 10))
        
        # Camera controls
        camera_controls = ttk.Frame(camera_col)
        camera_controls.pack(fill=tk.X)
        
        self.start_camera_btn = ttk.Button(
            camera_controls,
            text="Start",
            command=self._start_camera,
            style='Primary.TButton',
            width=8
        )
        self.start_camera_btn.pack(side=tk.LEFT, padx=2)
        
        self.stop_camera_btn = ttk.Button(
            camera_controls,
            text="Stop",
            command=self._stop_camera,
            state='disabled',
            width=8
        )
        self.stop_camera_btn.pack(side=tk.LEFT, padx=2)
        
        self.capture_btn = ttk.Button(
            camera_controls,
            text="Capture",
            command=self._capture_face,
            state='disabled',
            style='Success.TButton',
            width=10
        )
        self.capture_btn.pack(side=tk.LEFT, padx=2)
        
        # Right Column: Form
        form_col = ttk.Frame(content_container)
        form_col.grid(row=0, column=1, sticky='nsew')
        content_container.grid_columnconfigure(1, weight=1)
        
        # Student details form
        form_frame = ttk.Frame(form_col)
        form_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Enrollment Number
        ttk.Label(form_frame, text="Enrollment No:", style='Body.TLabel').grid(
            row=0, column=0, sticky=tk.W, pady=5
        )
        self.enrollment_entry = ttk.Entry(form_frame, width=25)
        self.enrollment_entry.grid(row=0, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        
        # Name
        ttk.Label(form_frame, text="Name:", style='Body.TLabel').grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        self.name_entry = ttk.Entry(form_frame, width=25)
        self.name_entry.grid(row=1, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        
        # Email
        ttk.Label(form_frame, text="Email:", style='Body.TLabel').grid(
            row=2, column=0, sticky=tk.W, pady=5
        )
        self.email_entry = ttk.Entry(form_frame, width=25)
        self.email_entry.grid(row=2, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        
        # Department
        ttk.Label(form_frame, text="Department:", style='Body.TLabel').grid(
            row=3, column=0, sticky=tk.W, pady=5
        )
        self.department_var = tk.StringVar(value="Computer Science")
        department_combo = ttk.Combobox(
            form_frame,
            textvariable=self.department_var,
            values=["Computer Science", "Electronics", "Mechanical", "Civil"],
            state='readonly',
            width=23
        )
        department_combo.grid(row=3, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        
        # Year
        ttk.Label(form_frame, text="Year:", style='Body.TLabel').grid(
            row=4, column=0, sticky=tk.W, pady=5
        )
        self.year_var = tk.IntVar(value=1)
        year_spin = ttk.Spinbox(form_frame, from_=1, to=4, textvariable=self.year_var, width=23)
        year_spin.grid(row=4, column=1, sticky=tk.EW, pady=5, padx=(10, 0))
        
        form_frame.grid_columnconfigure(1, weight=1)
        
        # Status label
        self.status_label = ttk.Label(
            form_col,
            text="",
            style='Body.TLabel',
            foreground=COLORS['success'],
            wraplength=200
        )
        self.status_label.pack(pady=(0, 10), anchor=tk.W)
        
        # Register button
        self.register_btn = ttk.Button(
            form_col,
            text="Register Student",
            command=self._register_student,
            state='normal',
            style='Success.TButton'
        )
        self.register_btn.pack(fill=tk.X, pady=10)
    
    def _open_change_password(self):
        """Open the change password dialog for admin."""
        ChangePasswordDialog(self, self.db_manager, self.user)

    def _logout(self):
        """Log out and return to login screen."""
        self.cleanup()
        self.winfo_toplevel()._logout()

    def _create_students_tab(self, parent):
        """Create the Manage Students tab with list and delete button."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Title row
        title_row = ttk.Frame(panel)
        title_row.pack(fill=tk.X, padx=20, pady=(20, 8))
        ttk.Label(
            title_row,
            text="Registered Students",
            style='Subheading.TLabel'
        ).pack(side=tk.LEFT)

        # Buttons (right side of title row)
        ttk.Button(
            title_row,
            text="🔄 Refresh",
            command=self._load_students_list
        ).pack(side=tk.RIGHT, padx=(4, 0))
        ttk.Button(
            title_row,
            text="🗑 Delete Student",
            style='Danger.TButton',
            command=self._delete_selected_student
        ).pack(side=tk.RIGHT, padx=(4, 0))

        # Treeview
        tree_frame = ttk.Frame(panel)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        vsb = ttk.Scrollbar(tree_frame, orient='vertical')
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        cols = ('Enrollment No', 'Name', 'Email', 'Department', 'Year')
        self.students_tree = ttk.Treeview(
            tree_frame,
            columns=cols,
            show='headings',
            yscrollcommand=vsb.set,
            style='Custom.Treeview'
        )
        col_widths = [130, 180, 200, 160, 60]
        for col, w in zip(cols, col_widths):
            self.students_tree.heading(col, text=col)
            self.students_tree.column(col, width=w, minwidth=50)
        self.students_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.config(command=self.students_tree.yview)

        # Load data
        self._load_students_list()

    def _load_students_list(self):
        """Refresh the students treeview."""
        if not hasattr(self, 'students_tree'):
            return
        for item in self.students_tree.get_children():
            self.students_tree.delete(item)
        students = self.student_controller.get_all_students_list()
        for s in students:
            self.students_tree.insert(
                '', 'end',
                iid=s['enrollment_number'],
                values=(s['enrollment_number'], s['name'], s['email'], s['department'], s['year'])
            )

    def _delete_selected_student(self):
        """Delete the selected student after confirmation."""
        selected = self.students_tree.selection()
        if not selected:
            from tkinter import messagebox
            messagebox.showwarning("No Selection", "Please select a student to delete.")
            return
        enrollment = selected[0]  # iid is enrollment_number
        # Get name for display
        values = self.students_tree.item(enrollment, 'values')
        name = values[1] if values else enrollment

        from tkinter import messagebox
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f'Are you sure you want to permanently delete student "{name}" ({enrollment})?\n\nThis will also remove all their attendance records.',
            icon='warning'
        )
        if not confirm:
            return

        success, message = self.student_controller.delete_student(enrollment)
        if success:
            show_success("Deleted", message)
            self._load_students_list()
        else:
            show_error("Delete Failed", message)

    def _create_teachers_tab(self, parent):
        """Create the Manage Teachers tab content."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        ttk.Label(
            panel,
            text="Teacher Account Management",
            style='Subheading.TLabel'
        ).pack(padx=20, pady=(20, 8), anchor=tk.W)

        ttk.Label(
            panel,
            text=(
                "Create and manage per-subject teacher accounts.\n"
                "Each teacher gets a unique username/password and an assigned subject."
            ),
            style='Body.TLabel',
            wraplength=600,
            justify=tk.LEFT
        ).pack(padx=20, pady=(0, 20), anchor=tk.W)

        ttk.Button(
            panel,
            text="👨\u200d🏫  Open Teacher Manager",
            style='Primary.TButton',
            command=lambda: ManageTeachersDialog(self, self.db_manager)
        ).pack(padx=20, pady=10, ipadx=10, ipady=6)

    def _create_logs_panel(self, parent):
        """Create system logs panel."""
        panel = ttk.Frame(parent, style='Card.TFrame')
        panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        ttk.Label(
            panel,
            text="System Logs",
            style='Subheading.TLabel'
        ).pack(padx=20, pady=(20, 10), anchor=tk.W)
        
        # Logs text area
        self.logs_text = scrolledtext.ScrolledText(
            panel,
            wrap=tk.WORD,
            font=FONTS['small'],
            height=30,
            state='disabled'
        )
        self.logs_text.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
        
        # Refresh button
        ttk.Button(
            panel,
            text="🔄 Refresh Logs",
            command=self._load_logs
        ).pack(padx=20, pady=(0, 20))

        # Load logs
        self._load_logs()

    def _create_report_panel(self, parent):
        """Create the Attendance Report panel with date+session search and CSV export."""
        if not self.attendance_controller:
            ttk.Label(
                parent,
                text="Attendance controller not available.",
                style='Body.TLabel'
            ).pack(padx=20, pady=40)
            return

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

        self.report_tree.tag_configure('present', foreground='#2ecc71')
        self.report_tree.tag_configure('absent',  foreground='#e74c3c')

        self.report_tree.pack(fill=tk.BOTH, expand=True)
        vsb.config(command=self.report_tree.yview)
        hsb.config(command=self.report_tree.xview)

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
        """Step 2: filter results by the selected session."""
        date_str = self.report_date_entry.get().strip()
        if not date_str:
            messagebox.showwarning("Input Required", "Please enter a date in YYYY-MM-DD format.")
            return

        selected = self.session_filter_var.get()
        session_name = ""
        if selected and selected != "All Sessions" and hasattr(self, '_session_map'):
            session_name = self._session_map.get(selected, "")

        for item in self.report_tree.get_children():
            self.report_tree.delete(item)
        self._report_data = []
        self.download_csv_btn.config(state='disabled')
        self.report_summary_label.config(text="Searching…")

        rows = self.attendance_controller.get_attendance_for_date(date_str, session_name)

        if not rows:
            self.report_summary_label.config(text="No attendance records found for this date/session.")
            return

        present_count = absent_count = 0
        for row in rows:
            tag = 'present' if row['status'].lower() == 'present' else 'absent'
            self.report_tree.insert(
                '', 'end',
                values=(
                    row['enrollment_number'], row['name'], row['department'],
                    row['year'], row['course_code'], row['session_name'],
                    row['status'], row['marked_at']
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
            return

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

            messagebox.showinfo("Saved", f"Attendance report saved to:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save CSV:\n{e}")

    
    def _start_camera(self):
        """Start camera feed."""
        try:
            config = CameraConfig(source=0, width=640, height=480)
            self.camera = ThreadedCamera(config)
            
            if not self.camera.start():
                raise Exception("Failed to start camera")
            
            self.camera_running = True
            self.start_camera_btn.config(state='disabled')
            self.stop_camera_btn.config(state='normal')
            self.capture_btn.config(state='normal')
            
            # Start update loop
            self._update_camera_feed()
            
        except Exception as e:
            show_error("Camera Error", f"Failed to start camera: {e}")
    
    def _stop_camera(self):
        """Stop camera feed."""
        self.camera_running = False
        
        if self.camera:
            self.camera.stop()
            self.camera = None
        
        self.video_frame.clear()
        self.start_camera_btn.config(state='normal')
        self.stop_camera_btn.config(state='disabled')
        self.capture_btn.config(state='disabled')
    
    def _update_camera_feed(self):
        """Update camera feed loop."""
        if not self.camera_running or not self.camera:
            return
        
        ret, frame = self.camera.read()
        
        if ret and frame is not None:
            self.video_frame.update_frame(frame)
        
        # Schedule next update
        self.after(30, self._update_camera_feed)
    
    def _capture_face(self):
        """Capture face and generate embedding."""
        if not self.camera_running:
            return
        
        ret, frame = self.camera.read()
        
        if not ret or frame is None:
            show_error("Capture Error", "Failed to capture frame")
            return
        
        try:
            # Detect face
            detections = self.detector.detect(frame, min_confidence=0.9)
            
            if len(detections) == 0:
                show_error("No Face Detected", "No face detected in frame. Please position your face clearly.")
                return
            
            if len(detections) > 1:
                show_error("Multiple Faces", "Multiple faces detected. Please ensure only one person is in frame.")
                return
            
            # Get largest face
            detection = detections[0]
            x1, y1, x2, y2 = detection.bbox
            face_crop = frame[y1:y2, x1:x2]
            
            # Generate embedding
            self.captured_embedding = self.recognizer.generate_embedding(face_crop)
            
            # Draw bounding box
            display_frame = frame.copy()
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(
                display_frame,
                "Face Captured!",
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )
            
            self.video_frame.update_frame(display_frame)
            
            self.status_label.config(
                text="✓ Face captured successfully! Fill details and click Register.",
                foreground=COLORS['success']
            )
            # self.register_btn.config(state='normal') # Button is always normal now
            
        except Exception as e:
            show_error("Capture Error", f"Failed to process face: {e}")
    
    def _register_student(self):
        """Register student with captured face."""
        # Validate fields
        enrollment = self.enrollment_entry.get().strip()
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        department = self.department_var.get()
        year = self.year_var.get()
        
        if not all([enrollment, name, email, department]):
            show_error("Validation Error", "Please fill all required fields")
            return
        
        if self.captured_embedding is None:
            show_error("Validation Error", "Please capture face first")
            return
        
        # Register student
        success, student, message = self.student_controller.register_student(
            enrollment_number=enrollment,
            name=name,
            email=email,
            department=department,
            year=year,
            embedding=self.captured_embedding
        )
        
        if success:
            show_success("Success", message)
            self._clear_form()
        else:
            show_error("Registration Failed", message)
    
    def _clear_form(self):
        """Clear registration form."""
        self.enrollment_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.department_var.set("Computer Science")
        self.year_var.set(1)
        self.captured_embedding = None
        self.status_label.config(text="")
        self.register_btn.config(state='normal')
    
    def _load_logs(self):
        """Load system logs."""
        try:
            from database.repositories import SystemLogRepository
            
            with self.db_manager.session_scope() as session:
                log_repo = SystemLogRepository(session)
                logs = log_repo.get_recent_logs(limit=100)
                
                self.logs_text.config(state='normal')
                self.logs_text.delete(1.0, tk.END)
                
                for log in logs:
                    timestamp = log.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                    log_line = f"[{timestamp}] [{log.level.value.upper()}] {log.message}\n"
                    self.logs_text.insert(tk.END, log_line)
                
                self.logs_text.config(state='disabled')
                self.logs_text.see(tk.END)
                
        except Exception as e:
            print(f"Error loading logs: {e}")
    
    def cleanup(self):
        """Cleanup resources when switching screens."""
        self._stop_camera()