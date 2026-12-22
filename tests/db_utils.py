"""Helpers for keeping database tests isolated from the developer database.

Supports both SQLite and PostgreSQL databases.
"""

import os


def bind_database(path):
    """Point the imported database module and environment at a test DB.
    
    For SQLite: sets DB_PATH to the test database path.
    For PostgreSQL: sets DATABASE_URL to the test database URL.
    
    Returns:
        Tuple of (previous_db_path, previous_musicverse_db_path, previous_db_url)
        where previous_db_path is the original database.DB_PATH value.
    """
    from musicverse.core import database

    previous_db_path = database.DB_PATH
    previous_musicverse_db_path = os.environ.get("MUSICVERSE_DB_PATH")
    previous_db_url = os.environ.get("DATABASE_URL")
    
    database.DB_PATH = os.path.abspath(path)
    os.environ["MUSICVERSE_DB_PATH"] = database.DB_PATH
    
    # Force reload of DB_ENGINE and DB_CONFIG
    database.DATABASE_URL = ""
    database.DB_CONFIG = {
        "engine": "sqlite",
        "path": database.DB_PATH
    }
    database.DB_ENGINE = "sqlite"
    
    return (previous_db_path, previous_musicverse_db_path, previous_db_url)


def restore_database(path):
    """Restore the database module path saved by :func:`bind_database`.
    
    Args:
        path: Tuple returned by bind_database (previous_db_path, previous_musicverse_db_path, previous_db_url)
    """
    from musicverse.core import database

    previous_db_path, previous_musicverse_db_path, previous_db_url = path
    
    # Restore module state
    database.DB_PATH = previous_db_path
    
    # Restore MUSICVERSE_DB_PATH environment variable
    if previous_musicverse_db_path is None:
        os.environ.pop("MUSICVERSE_DB_PATH", None)
    else:
        os.environ["MUSICVERSE_DB_PATH"] = previous_musicverse_db_path
    
    # Restore DATABASE_URL environment variable
    if previous_db_url is None:
        os.environ.pop("DATABASE_URL", None)
    else:
        os.environ["DATABASE_URL"] = previous_db_url
    
    # Reload DB_ENGINE and DB_CONFIG based on current environment
    database.DATABASE_URL = os.environ.get("DATABASE_URL", "")
    from musicverse.core.database import _is_postgresql_url, _parse_database_url
    if database.DATABASE_URL and _is_postgresql_url(database.DATABASE_URL):
        database.DB_CONFIG = _parse_database_url(database.DATABASE_URL)
        database.DB_ENGINE = "postgresql"
    else:
        database.DB_CONFIG = {
            "engine": "sqlite",
            "path": database.DB_PATH
        }
        database.DB_ENGINE = "sqlite"
