"""
Custom message boxes and dialogs.
"""

from tkinter import messagebox


def show_error(title: str, message: str):
    """Show error message."""
    messagebox.showerror(title, message)


def show_success(title: str, message: str):
    """Show success message."""
    messagebox.showinfo(title, message)


def show_warning(title: str, message: str):
    """Show warning message."""
    messagebox.showwarning(title, message)


def ask_yes_no(title: str, message: str) -> bool:
    """
    Ask yes/no question.
    
    Returns:
        True if yes, False if no
    """
    return messagebox.askyesno(title, message)


def ask_ok_cancel(title: str, message: str) -> bool:
    """
    Ask OK/Cancel question.
    
    Returns:
        True if OK, False if Cancel
    """
    return messagebox.askokcancel(title, message)