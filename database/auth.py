"""
Authentication and authorization module.
Handles password hashing, user verification, and role-based access control.
"""

import bcrypt
from typing import Optional, Tuple
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from database.models import User, UserRole, SystemLog, LogLevel


class PasswordHasher:
    """Password hashing using bcrypt."""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            Hashed password string
        """
        # Generate salt and hash password
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            password: Plain text password
            password_hash: Stored password hash
            
        Returns:
            True if password matches, False otherwise
        """
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                password_hash.encode('utf-8')
            )
        except Exception:
            return False


class AuthenticationService:
    """Service for user authentication and management."""
    
    def __init__(self, session: Session):
        """
        Initialize authentication service.
        
        Args:
            session: SQLAlchemy database session
        """
        self.session = session
        self.hasher = PasswordHasher()
    
    def register_user(self,
                     username: str,
                     password: str,
                     email: str,
                     role: UserRole = UserRole.TEACHER,
                     full_name: Optional[str] = None,
                     subject: Optional[str] = None) -> Tuple[bool, Optional[User], str]:
        """
        Register a new user.
        
        Args:
            username: Unique username
            password: Plain text password
            email: User email
            role: User role (default: TEACHER)
            full_name: User's full name
            
        Returns:
            Tuple of (success, user, message)
        """
        try:
            # Check if username exists
            existing_user = self.session.query(User).filter_by(username=username).first()
            if existing_user:
                return False, None, "Username already exists"
            
            # Check if email exists
            existing_email = self.session.query(User).filter_by(email=email).first()
            if existing_email:
                return False, None, "Email already registered"
            
            # Hash password
            password_hash = self.hasher.hash_password(password)
            
            # Create user
            user = User(
                username=username,
                email=email,
                password_hash=password_hash,
                role=role,
                full_name=full_name,
                subject=subject,
                is_active=True
            )
            
            self.session.add(user)
            self.session.commit()
            
            # Log registration
            self._log_event(
                level=LogLevel.INFO,
                message=f"New user registered: {username}",
                module="auth",
                user_id=user.id
            )
            
            return True, user, "User registered successfully"
            
        except Exception as e:
            self.session.rollback()
            return False, None, f"Registration failed: {str(e)}"
        
        
    def login(self, username: str, password: str) -> Tuple[bool, Optional[User], str]:
        """
        Authenticate user login.
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            Tuple of (success, user, message)
        """
        try:
            # Find user
            user = self.session.query(User).filter_by(username=username).first()
            
            if not user:
                self._log_event(
                    level=LogLevel.WARNING,
                    message=f"Failed login attempt for non-existent user: {username}",
                    module="auth"
                )
                return False, None, "Invalid username or password"
            
            # Check if user is active
            if not user.is_active:
                return False, None, "Account is deactivated"
            
            # Verify password
            if not self.hasher.verify_password(password, user.password_hash):
                self._log_event(
                    level=LogLevel.WARNING,
                    message=f"Failed login attempt for user: {username}",
                    module="auth",
                    user_id=user.id
                )
                return False, None, "Invalid username or password"
            
            # Update last login
            user.last_login = datetime.now(timezone.utc)
            self.session.commit()
            
            # Log successful login
            self._log_event(
                level=LogLevel.INFO,
                message=f"User logged in: {username}",
                module="auth",
                user_id=user.id
            )
            
            return True, user, "Login successful"
            
        except Exception as e:
            return False, None, f"Login failed: {str(e)}"
    
    def change_password(self, user_id: int, old_password: str, new_password: str) -> Tuple[bool, str]:
        """
        Change user password.
        
        Args:
            user_id: User ID
            old_password: Current password
            new_password: New password
            
        Returns:
            Tuple of (success, message)
        """
        try:
            user = self.session.query(User).filter_by(id=user_id).first()
            
            if not user:
                return False, "User not found"
            
            # Verify old password
            if not self.hasher.verify_password(old_password, user.password_hash):
                return False, "Current password is incorrect"
            
            # Hash and set new password
            user.password_hash = self.hasher.hash_password(new_password)
            self.session.commit()
            
            self._log_event(
                level=LogLevel.INFO,
                message=f"Password changed for user: {user.username}",
                module="auth",
                user_id=user.id
            )
            
            return True, "Password changed successfully"
            
        except Exception as e:
            self.session.rollback()
            return False, f"Password change failed: {str(e)}"
    
    def deactivate_user(self, user_id: int) -> Tuple[bool, str]:
        """Deactivate a user account."""
        try:
            user = self.session.query(User).filter_by(id=user_id).first()
            
            if not user:
                return False, "User not found"
            
            user.is_active = False
            self.session.commit()
            
            self._log_event(
                level=LogLevel.INFO,
                message=f"User deactivated: {user.username}",
                module="auth",
                user_id=user.id
            )
            
            return True, "User deactivated"
            
        except Exception as e:
            self.session.rollback()
            return False, f"Deactivation failed: {str(e)}"
    
    def _log_event(self, level: LogLevel, message: str, module: str, user_id: Optional[int] = None):
        """Log authentication event."""
        try:
            log = SystemLog(
                level=level,
                message=message,
                module=module,
                user_id=user_id
            )
            self.session.add(log)
            self.session.commit()
        except Exception:
            pass  # Don't fail auth operations due to logging errors
        from database.models import User

    def get_user_by_username(self, username: str):
        return self.session.query(User).filter(User.username == username).first()

    def update_password(self, user_id: int, new_password: str):
        user = self.session.query(User).get(user_id)
        if not user:
            return False

        # Reuse your existing hashing logic
        user.password_hash = self._hash_password(new_password)
        self.session.commit()
        return True


class RoleChecker:
    """Role-based access control checker."""
    
    @staticmethod
    def require_admin(user: User) -> bool:
        """Check if user is admin."""
        return user.role == UserRole.ADMIN
    
    @staticmethod
    def require_teacher(user: User) -> bool:
        """Check if user is teacher or admin."""
        return user.role in (UserRole.ADMIN, UserRole.TEACHER)
    
    @staticmethod
    def can_create_session(user: User) -> bool:
        """Check if user can create attendance sessions."""
        return user.role in (UserRole.ADMIN, UserRole.TEACHER)
    
    @staticmethod
    def can_manage_students(user: User) -> bool:
        """Check if user can manage students."""
        return user.role in (UserRole.ADMIN, UserRole.TEACHER)
    
    @staticmethod
    def can_view_reports(user: User) -> bool:
        """Check if user can view reports."""
        return user.role in (UserRole.ADMIN, UserRole.TEACHER, UserRole.VIEWER)