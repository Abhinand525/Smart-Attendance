"""
Authentication controller for UI.
"""

from typing import Tuple, Optional, Dict, Any
from database.session import DatabaseManager
from database.auth import AuthenticationService
from database.models import User, UserRole


class AuthController:
    """Controller for authentication operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize auth controller.
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
    
    def login(self, username: str, password: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
        """
        Authenticate user.
        
        Args:
             username: Username
             password: Password
             
        Returns:
             Tuple of (success, user_dict, message)
        """
        try:
            # Create a session scope
            # Note: session_scope is a context manager on the db_manager
            with self.db_manager.session_scope() as session:
                auth_service = AuthenticationService(session)
                
                success, user, msg = auth_service.login(username, password)
                
                if not success:
                    return False, None, msg
                
                # Convert ORM User to plain data object to decouple UI from DB session
                user_dto = {
                    "id": user.id,
                    "username": user.username,
                    "role": user.role,
                    "full_name": user.full_name,
                    "subject": user.subject  # Subject assigned by admin
                }
                return True, user_dto, msg
                
        except Exception as e:
            return False, None, f"Login error: {str(e)}"
    
    def can_access_admin(self, user: Dict[str, Any]) -> bool:
        """Check if user can access admin dashboard."""
        if not user or "role" not in user:
            return False
        return user["role"] == UserRole.ADMIN
    
    def can_access_teacher(self, user: Dict[str, Any]) -> bool:
        """Check if user can access teacher dashboard."""
        if not user or "role" not in user:
            return False
        return user["role"] in (UserRole.ADMIN, UserRole.TEACHER)
