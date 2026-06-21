"""
Database session management and configuration.
Handles SQLAlchemy engine and session creation.
"""

import os
from pathlib import Path
from typing import Generator, Optional
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session, scoped_session
from sqlalchemy.pool import StaticPool

from database.models import Base


class DatabaseConfig:
    """Database configuration."""
    
    def __init__(self, 
                 db_path: Optional[str] = None,
                 echo: bool = False,
                 pool_size: int = 5,
                 max_overflow: int = 10):
        """
        Initialize database configuration.
        
        Args:
            db_path: Path to SQLite database file. If None, uses default.
            echo: Whether to log SQL queries
            pool_size: Connection pool size
            max_overflow: Max connections beyond pool_size
        """
        if db_path is None:
            # Default path: data/database/attendance.db
            base_dir = Path(__file__).parent.parent
            db_dir = base_dir / 'data' / 'database'
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(db_dir / 'attendance.db')
        
        self.db_path = db_path
        self.db_url = f"sqlite:///{db_path}"
        self.echo = echo
        self.pool_size = pool_size
        self.max_overflow = max_overflow


class DatabaseManager:
    """
    Database manager for handling connections and sessions.
    Implements singleton pattern to ensure single engine instance.
    """
    
    _instance: Optional['DatabaseManager'] = None
    
    def __new__(cls, config: Optional[DatabaseConfig] = None):
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config: Optional[DatabaseConfig] = None):
        """Initialize database manager."""
        if self._initialized:
            return
        
        self.config = config or DatabaseConfig()
        self.engine: Optional[Engine] = None
        self.SessionLocal: Optional[sessionmaker] = None
        self.scoped_session_factory: Optional[scoped_session] = None
        
        self._initialize_engine()
        self._initialized = True
    
    def _initialize_engine(self) -> None:
        """Initialize SQLAlchemy engine and session factory."""
        # Create engine with appropriate settings
        if self.config.db_url.startswith('sqlite'):
            # SQLite-specific settings
            self.engine = create_engine(
                self.config.db_url,
                echo=self.config.echo,
                connect_args={"check_same_thread": False},  # Allow multi-threading
                poolclass=StaticPool  # Use static pool for SQLite
            )
            
            # Enable foreign key support for SQLite
            @event.listens_for(self.engine, "connect")
            def set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        else:
            # Other databases (PostgreSQL, MySQL)
            self.engine = create_engine(
                self.config.db_url,
                echo=self.config.echo,
                pool_size=self.config.pool_size,
                max_overflow=self.config.max_overflow
            )
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        # Create scoped session for thread-safe access
        self.scoped_session_factory = scoped_session(self.SessionLocal)
        
        print(f"[Database] Connected to: {self.config.db_path}")
    
    def create_tables(self) -> None:
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
        print("[Database] Tables created successfully")
    
    def drop_tables(self) -> None:
        """Drop all database tables (use with caution!)."""
        Base.metadata.drop_all(bind=self.engine)
        print("[Database] Tables dropped")
    
    def reset_database(self) -> None:
        """Reset database (drop and recreate tables)."""
        print("[Database] Resetting database...")
        self.drop_tables()
        self.create_tables()
        print("[Database] Database reset complete")
    
    def get_session(self) -> Session:
        """
        Get a new database session.
        Remember to close the session after use.
        
        Returns:
            SQLAlchemy Session object
        """
        return self.SessionLocal()
    
    def get_scoped_session(self) -> Session:
        """
        Get a scoped session (thread-safe).
        
        Returns:
            Scoped SQLAlchemy Session object
        """
        return self.scoped_session_factory()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        Provide a transactional scope for database operations.
        
        Usage:
            with db_manager.session_scope() as session:
                user = session.query(User).first()
        
        Yields:
            SQLAlchemy Session object
        """
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def close(self) -> None:
        """Close database connections."""
        if self.scoped_session_factory:
            self.scoped_session_factory.remove()
        if self.engine:
            self.engine.dispose()
        print("[Database] Connections closed")


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


def get_db_manager(config: Optional[DatabaseConfig] = None) -> DatabaseManager:
    """
    Get global database manager instance.
    
    Args:
        config: Database configuration (only used on first call)
        
    Returns:
        DatabaseManager instance
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(config)
    return _db_manager


def get_db_session() -> Generator[Session, None, None]:
    """
    Dependency injection for database session.
    Used with FastAPI or similar frameworks.
    
    Yields:
        SQLAlchemy Session object
    """
    db_manager = get_db_manager()
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()


# Convenience function
def init_database(db_path: Optional[str] = None, echo: bool = False) -> DatabaseManager:
    """
    Initialize database with configuration.
    
    Args:
        db_path: Path to SQLite database
        echo: Whether to log SQL queries
        
    Returns:
        DatabaseManager instance
    """
    config = DatabaseConfig(db_path=db_path, echo=echo)
    db_manager = get_db_manager(config)
    db_manager.create_tables()
    return db_manager