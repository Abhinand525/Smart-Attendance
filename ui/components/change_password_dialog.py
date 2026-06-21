"""
Change Password Dialog - lets any logged-in user change their own password.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from ui.styles import COLORS, FONTS
from database.auth import AuthenticationService


class ChangePasswordDialog(tk.Toplevel):
    """Dialog for a user to change their own password."""

    def __init__(self, parent, db_manager, user):
        """
        Args:
            parent: Parent widget
            db_manager: DatabaseManager instance
            user: Current user dict (must have 'id', 'username', 'subject')
        """
        super().__init__(parent)
        self.db_manager = db_manager
        self.user = user

        self.title("Change Password")
        self.geometry("380x360")
        self.resizable(False, False)

        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 190
        y = (self.winfo_screenheight() // 2) - 180
        self.geometry(f"380x360+{x}+{y}")

        self.transient(parent)
        self.grab_set()
        self._create_widgets()

    def _create_widgets(self):
        frame = ttk.Frame(self, padding=28)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="🔑  Change Password",
                  font=FONTS['subheading']).pack(anchor=tk.W, pady=(0, 4))

        # Show who is logged in
        subject = self.user.get('subject')
        info = f"User: {self.user['username']}"
        if subject:
            info += f"  |  Subject: {subject}"
        ttk.Label(frame, text=info, font=FONTS['small'],
                  foreground=COLORS['text_secondary']).pack(anchor=tk.W, pady=(0, 18))

        # Fields
        ttk.Label(frame, text="Current Password:", font=FONTS['body']).pack(anchor=tk.W)
        self.old_entry = ttk.Entry(frame, show='*', width=30)
        self.old_entry.pack(fill=tk.X, pady=(4, 12))
        self.old_entry.focus()

        ttk.Label(frame, text="New Password (min 6 chars):", font=FONTS['body']).pack(anchor=tk.W)
        self.new_entry = ttk.Entry(frame, show='*', width=30)
        self.new_entry.pack(fill=tk.X, pady=(4, 12))

        ttk.Label(frame, text="Confirm New Password:", font=FONTS['body']).pack(anchor=tk.W)
        self.confirm_entry = ttk.Entry(frame, show='*', width=30)
        self.confirm_entry.pack(fill=tk.X, pady=(4, 20))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Update Password",
                   style='Primary.TButton',
                   command=self._submit).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        ttk.Button(btn_frame, text="Cancel",
                   command=self.destroy).pack(side=tk.LEFT, expand=True, fill=tk.X)

        # Bind Enter
        self.confirm_entry.bind('<Return>', lambda e: self._submit())

    def _submit(self):
        old_pw = self.old_entry.get()
        new_pw = self.new_entry.get()
        confirm = self.confirm_entry.get()

        if not old_pw or not new_pw or not confirm:
            messagebox.showerror("Missing Fields", "All fields are required.", parent=self)
            return
        if len(new_pw) < 6:
            messagebox.showerror("Too Short", "New password must be at least 6 characters.", parent=self)
            return
        if new_pw != confirm:
            messagebox.showerror("Mismatch", "New passwords do not match.", parent=self)
            return

        with self.db_manager.session_scope() as session:
            auth = AuthenticationService(session)
            success, message = auth.change_password(
                user_id=self.user['id'],
                old_password=old_pw,
                new_password=new_pw
            )

        if success:
            messagebox.showinfo(
                "Password Changed",
                "Your password has been updated successfully.\nPlease log in again.",
                parent=self
            )
            self.destroy()
            # Close the whole app so user must re-login
            self.master.master.destroy()
        else:
            messagebox.showerror("Error", message, parent=self)
