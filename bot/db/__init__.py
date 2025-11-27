"""
Database models and operations for the bot.
"""

from .models import Base, SearchQuery, User, UserSearchResult, Vacancy

# Export models for easy access
__all__ = [
    "Base",
    "User",
    "SearchQuery",
    "Vacancy",
    "UserSearchResult",
]

# Database initialization can go here
def init_database(engine):
    """
    Initialize database tables.
    
    Args:
        engine: SQLAlchemy engine instance
    """
    Base.metadata.create_all(engine)
    print("Database tables created successfully")

# You can also include common database operations
def get_session_factory(engine):
    """
    Create a session factory for database operations.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Returns:
        sessionmaker instance
    """
    from sqlalchemy.orm import sessionmaker
    return sessionmaker(bind=engine)
