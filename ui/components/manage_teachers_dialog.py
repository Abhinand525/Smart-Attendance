"""
Teacher Management Dialog - allows admin to list, add, toggle, and reset passwords
for teacher accounts directly in the desktop app.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from ui.styles import COLORS, FONTS
from database.models import UserRole
from database.auth import AuthenticationService, PasswordHasher


class ManageTeachersDialog(tk.Toplevel):
    """Dialog for admin to manage teacher accounts."""

    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db_manager = db_manager

        self.title("Manage Teachers")
        self.geometry("800x560")
        self.resizable(True, True)

        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 400
        y = (self.winfo_screenheight() // 2) - 280
        self.geometry(f"800x560+{x}+{y}")

        self.transient(parent)
        self.grab_set()

        self._create_widgets()
        self._load_teachers()

    # ── UI ────────────────────────────────────────────────────────────────

    def _create_widgets(self):
        """Build the dialog layout."""
        # Header
        header = ttk.Frame(self, style='Card.TFrame')
        header.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(header, text="👨‍🏫  Manage Teachers",
                  font=FONTS['heading']).pack(side=tk.LEFT, padx=15, pady=10)
        ttk.Button(header, text="➕ Add Teacher",
                   style='Primary.TButton',
                   command=self._open_add_dialog).pack(side=tk.RIGHT, padx=15, pady=10)

        # Treeview
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))

        vsb = ttk.Scrollbar(tree_frame, orient='vertical')
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        cols = ('Full Name', 'Username', 'Subject', 'Last Login', 'Status')
        self.tree = ttk.Treeview(tree_frame, columns=cols, show='headings',
                                 yscrollcommand=vsb.set, style='Custom.Treeview')
        col_widths = [160, 130, 160, 140, 80]
        for col, w in zip(cols, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, minwidth=60)

        self.tree.tag_configure('active', foreground='#2ecc71')
        self.tree.tag_configure('inactive', foreground='#e74c3c')
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.config(command=self.tree.yview)

        # Action buttons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=10, pady=8)

        ttk.Button(btn_frame, text="🔄 Refresh",
                   command=self._load_teachers).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="🔑 Reset Password",
                   command=self._reset_password).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="⚡ Toggle Active/Inactive",
                   command=self._toggle_active).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="🗑 Delete Teacher",
                   style='Danger.TButton',
                   command=self._delete_teacher).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Close",
                   command=self.destroy).pack(side=tk.RIGHT, padx=4)

    # ── Data ──────────────────────────────────────────────────────────────

    def _load_teachers(self):
        """Fetch and display all teacher accounts."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        with self.db_manager.session_scope() as session:
            from database.models import User
            teachers = session.query(User).filter_by(
                role=UserRole.TEACHER
            ).order_by(User.full_name).all()

            rows = []
            for t in teachers:
                rows.append({
                    'id': t.id,
                    'full_name': t.full_name or t.username,
                    'username': t.username,
                    'subject': t.subject or '—',
                    'last_login': t.last_login.strftime('%Y-%m-%d %H:%M') if t.last_login else 'Never',
                    'is_active': t.is_active,
                })

        for r in rows:
            tag = 'active' if r['is_active'] else 'inactive'
            status = '✅ Active' if r['is_active'] else '❌ Inactive'
            self.tree.insert('', 'end', iid=str(r['id']),
                             values=(r['full_name'], r['username'],
                                     r['subject'], r['last_login'], status),
                             tags=(tag,))

    def _get_selected_id(self):
        """Return selected teacher's DB id, or None."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a teacher first.",
                                   parent=self)
            return None
        return int(selected[0])

    # ── Actions ───────────────────────────────────────────────────────────

    def _open_add_dialog(self):
        """Open the Add Teacher sub-dialog."""
        AddTeacherDialog(self, self.db_manager)
        self._load_teachers()

    def _toggle_active(self):
        """Activate or deactivate selected teacher."""
        tid = self._get_selected_id()
        if tid is None:
            return

        with self.db_manager.session_scope() as session:
            from database.models import User
            teacher = session.query(User).filter_by(id=tid).first()
            if not teacher:
                messagebox.showerror("Error", "Teacher not found.", parent=self)
                return
            teacher.is_active = not teacher.is_active
            name = teacher.full_name or teacher.username
            state = "activated" if teacher.is_active else "deactivated"

        messagebox.showinfo("Done", f'Teacher "{name}" has been {state}.', parent=self)
        self._load_teachers()

    def _reset_password(self):
        """Admin resets selected teacher's password."""
        tid = self._get_selected_id()
        if tid is None:
            return

        new_pw = simpledialog.askstring(
            "Reset Password",
            "Enter new password for this teacher (min 6 characters):",
            show='*', parent=self
        )
        if not new_pw:
            return
        if len(new_pw) < 6:
            messagebox.showerror("Too Short", "Password must be at least 6 characters.", parent=self)
            return

        with self.db_manager.session_scope() as session:
            from database.models import User
            teacher = session.query(User).filter_by(id=tid).first()
            if not teacher:
                messagebox.showerror("Error", "Teacher not found.", parent=self)
                return
            teacher.password_hash = PasswordHasher.hash_password(new_pw)
            name = teacher.full_name or teacher.username

        messagebox.showinfo("Done", f'Password for "{name}" reset successfully.', parent=self)

    def _delete_teacher(self):
        """Permanently delete the selected teacher account."""
        tid = self._get_selected_id()
        if tid is None:
            return

        with self.db_manager.session_scope() as session:
            from database.models import User
            teacher = session.query(User).filter_by(id=tid).first()
            if not teacher:
                messagebox.showerror("Error", "Teacher not found.", parent=self)
                return
            name = teacher.full_name or teacher.username

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f'Are you sure you want to permanently delete teacher "{name}"?\n\nThis action cannot be undone.',
            icon='warning',
            parent=self
        )
        if not confirm:
            return

        try:
            with self.db_manager.session_scope() as session:
                from database.models import User, AttendanceSession, SystemLog
                # Re-assign attendance sessions to admin (created_by is NOT NULL)
                session.query(AttendanceSession).filter_by(created_by=tid).update(
                    {"created_by": 1}, synchronize_session=False
                )
                # Null out system log references (user_id is nullable)
                session.query(SystemLog).filter_by(user_id=tid).update(
                    {"user_id": None}, synchronize_session=False
                )
                teacher = session.query(User).filter_by(id=tid).first()
                if teacher:
                    session.delete(teacher)
            messagebox.showinfo("Deleted", f'Teacher "{name}" has been deleted.', parent=self)
            self._load_teachers()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete teacher:\n{e}", parent=self)


# ─── Add Teacher Dialog ────────────────────────────────────────────────────────

class AddTeacherDialog(tk.Toplevel):
    """Sub-dialog to create a new teacher account."""

    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db_manager = db_manager

        self.title("Add Teacher")
        self.geometry("440x420")
        self.resizable(False, False)

        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 220
        y = (self.winfo_screenheight() // 2) - 210
        self.geometry(f"440x420+{x}+{y}")

        self.transient(parent)
        self.grab_set()
        self._create_widgets()

    def _create_widgets(self):
        frame = ttk.Frame(self, padding=24)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Create New Teacher Account",
                  font=FONTS['subheading']).grid(
            row=0, column=0, columnspan=2, pady=(0, 20), sticky=tk.W)

        fields = [
            ("Full Name:", "full_name"),
            ("Subject:", "subject"),
            ("Username:", "username"),
            ("Email:", "email"),
            ("Password:", "password"),
            ("Confirm Password:", "confirm_password"),
        ]
        self._entries = {}
        for i, (label, key) in enumerate(fields, start=1):
            ttk.Label(frame, text=label, font=FONTS['body']).grid(
                row=i, column=0, sticky=tk.W, pady=5, padx=(0, 10))
            show = '*' if 'password' in key else ''
            e = ttk.Entry(frame, width=28, show=show)
            e.grid(row=i, column=1, sticky=tk.EW, pady=5)
            self._entries[key] = e

        frame.grid_columnconfigure(1, weight=1)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2,
                       sticky=tk.EW, pady=(20, 0))
        ttk.Button(btn_frame, text="✅ Create Teacher",
                   style='Primary.TButton',
                   command=self._submit).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        ttk.Button(btn_frame, text="Cancel",
                   command=self.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X)

        self._entries['full_name'].focus()

    def _submit(self):
        """Validate and create teacher account."""
        data = {k: e.get().strip() for k, e in self._entries.items()}

        if not all([data['full_name'], data['subject'], data['username'], data['email'], data['password']]):
            messagebox.showerror("Missing Fields", "All fields are required.", parent=self)
            return
        if len(data['password']) < 6:
            messagebox.showerror("Weak Password", "Password must be at least 6 characters.", parent=self)
            return
        if data['password'] != data['confirm_password']:
            messagebox.showerror("Mismatch", "Passwords do not match.", parent=self)
            return

        with self.db_manager.session_scope() as session:
            auth = AuthenticationService(session)
            success, user, message = auth.register_user(
                username=data['username'],
                password=data['password'],
                email=data['email'],
                role=UserRole.TEACHER,
                full_name=data['full_name'],
                subject=data['subject'],
            )

        if success:
            messagebox.showinfo(
                "Created",
                f"Teacher account '{data['username']}' for subject '{data['subject']}' created.",
                parent=self
            )
            self.destroy()
        else:
            messagebox.showerror("Error", message, parent=self)
