"""Database management for MusicVerse (SQLite or PostgreSQL).

Handles database connections, schema initialization, and migrations.
Supports both SQLite (default) and PostgreSQL (when DATABASE_URL is set).
"""
import os
import re
import sqlite3
from typing import Optional, Any
from urllib.parse import urlparse, unquote

try:
    import psycopg2
    from psycopg2 import sql, OperationalError
    from psycopg2.extras import DictCursor
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False

from .models import Song, Playlist, PlaylistSong, User, UserFavorite


# Database path: MusicVerse/musicverse.db (at repository root)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_PATH = os.path.join(REPO_ROOT, "musicverse.db")
DB_PATH = os.path.abspath(os.environ.get("MUSICVERSE_DB_PATH") or DEFAULT_DB_PATH)

# Database engine detection
DATABASE_URL = os.environ.get("DATABASE_URL", "")


def _is_postgresql_url(url: str) -> bool:
    """Check if the given URL is a PostgreSQL connection string."""
    return url.startswith("postgresql://") or url.startswith("postgres://")


def _parse_database_url(url: str) -> dict:
    """Parse a DATABASE_URL into components."""
    if not _is_postgresql_url(url):
        return {"engine": "sqlite", "path": url}
    
    parsed = urlparse(url)
    return {
        "engine": "postgresql",
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
        "dbname": parsed.path.lstrip("/"),
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
    }


# Determine database configuration
if DATABASE_URL and _is_postgresql_url(DATABASE_URL):
    DB_CONFIG = _parse_database_url(DATABASE_URL)
    DB_ENGINE = "postgresql"
else:
    DB_CONFIG = {
        "engine": "sqlite",
        "path": os.path.abspath(os.environ.get("MUSICVERSE_DB_PATH") or DEFAULT_DB_PATH)
    }
    DB_ENGINE = "sqlite"


def get_placeholder() -> str:
    """Return the parameter placeholder for the current database engine."""
    return "%s" if DB_ENGINE == "postgresql" else "?"


def get_db_connection():
    """Get a database connection with foreign keys enabled and dict-like rows.
    
    For SQLite: activates foreign keys via PRAGMA.
    For PostgreSQL: uses DictCursor for dict-like results.
    Returns a connection object compatible with the current engine.
    """
    if DB_ENGINE == "sqlite":
        conn = sqlite3.connect(DB_CONFIG["path"])
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn
    elif DB_ENGINE == "postgresql":
        if not POSTGRES_AVAILABLE:
            raise ImportError(
                "psycopg2 is required for PostgreSQL support. "
                "Install it with: pip install psycopg2-binary"
            )
        conn = psycopg2.connect(
            host=DB_CONFIG.get("host", "localhost"),
            port=DB_CONFIG.get("port", 5432),
            dbname=DB_CONFIG.get("dbname", "musicverse"),
            user=DB_CONFIG.get("user", "postgres"),
            password=DB_CONFIG.get("password", ""),
            cursor_factory=DictCursor,  # Enable dict-like access: row["column_name"]
        )
        conn.autocommit = False
        return conn
    else:
        raise ValueError(f"Unsupported database engine: {DB_ENGINE}")


def exec_sql(cursor, query: str, params: tuple = ()):
    """Execute a parameterized SQL query, handling both SQLite and PostgreSQL.
    
    For SQLite: uses ? as placeholder.
    For PostgreSQL: replaces ? with %s before execution.
    
    Args:
        cursor: A database cursor object.
        query: The SQL query string with ? placeholders.
        params: Tuple of parameters to substitute.
    
    Returns:
        The cursor object after execution.
    
    Note:
        This function assumes that all ? characters in the query are intended
        as parameter placeholders. If ? appears in string literals, it will
        be incorrectly replaced for PostgreSQL.
    """
    if DB_ENGINE == "sqlite":
        return cursor.execute(query, params)
    else:  # PostgreSQL
        # Replace ? with %s for PostgreSQL
        pg_query = query.replace("?", "%s")
        return cursor.execute(pg_query, params)


def insert_and_get_id(cursor, table: str, columns: str, values: str, params: tuple) -> int:
    """Insert a row and return the auto-generated ID (SQLite/PostgreSQL compatible).
    
    For SQLite: uses cursor.lastrowid.
    For PostgreSQL: uses RETURNING clause.
    
    Args:
        cursor: A database cursor object.
        table: Table name.
        columns: Column names for INSERT (e.g., "col1, col2").
        values: Placeholders for VALUES (e.g., "?, ?").
        params: Tuple of parameter values.
    
    Returns:
        The auto-generated ID of the inserted row.
    
    Raises:
        RuntimeError: If the INSERT failed or no ID was returned.
    """
    if DB_ENGINE == "sqlite":
        query = f"INSERT INTO {table} ({columns}) VALUES ({values})"
        exec_sql(cursor, query, params)
        last_id = cursor.lastrowid
        if last_id is None:
            raise RuntimeError(f"Failed to get lastrowid after INSERT into {table}")
        return last_id
    else:  # PostgreSQL
        # Build query with RETURNING
        query = f"INSERT INTO {table} ({columns}) VALUES ({values}) RETURNING id"
        pg_query = query.replace("?", "%s")
        cursor.execute(pg_query, params)
        row = cursor.fetchone()
        if row is None:
            raise RuntimeError(f"Failed to get ID after INSERT into {table} (no rows returned)")
        return row["id"]


def _get_table_columns(cursor, table_name: str) -> set:
    """Get the set of column names for a table (SQLite/PostgreSQL compatible)."""
    if DB_ENGINE == "sqlite":
        rows = cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
        return {row["name"] for row in rows}
    else:  # PostgreSQL
        # Use quote_ident to safely escape the table name
        from psycopg2 import sql
        query = sql.SQL("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = %s AND table_schema = 'public'
        """)
        cursor.execute(query, (table_name,))
        rows = cursor.fetchall()
        return {row["column_name"] for row in rows}


def _table_exists(cursor, table_name: str) -> bool:
    """Check if a table exists (SQLite/PostgreSQL compatible)."""
    if DB_ENGINE == "sqlite":
        cursor.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,)
        )
        return cursor.fetchone() is not None
    else:  # PostgreSQL
        cursor.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = %s",
            (table_name,)
        )
        return cursor.fetchone() is not None


def _migration_applied(cursor, migration_name: str) -> bool:
    """Check if a migration has already been applied."""
    if DB_ENGINE == "sqlite":
        cursor.execute("SELECT 1 FROM app_migrations WHERE name = ?", (migration_name,))
    else:
        cursor.execute("SELECT 1 FROM app_migrations WHERE name = %s", (migration_name,))
    return cursor.fetchone() is not None


def init_db():
    """Initialize tables and apply one-time migrations without demo songs.
    
    Creates the directory for the database file if it doesn't exist (SQLite only).
    The songs table remains empty until the user adds tracks.
    Supports both SQLite and PostgreSQL engines.
    """
    # Ensure the directory exists (SQLite only)
    if DB_ENGINE == "sqlite":
        os.makedirs(os.path.dirname(DB_CONFIG["path"]), exist_ok=True)
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Create app_migrations table first (needed for tracking)
        if DB_ENGINE == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_migrations (
                    name TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        else:  # PostgreSQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_migrations (
                    name TEXT PRIMARY KEY,
                    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        # Create songs table
        if DB_ENGINE == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY,
                    titre TEXT NOT NULL,
                    artiste TEXT NOT NULL,
                    album TEXT,
                    genre TEXT NOT NULL DEFAULT '',
                    is_favorite BOOLEAN DEFAULT FALSE,
                    audio_file TEXT,
                    cover_file TEXT,
                    created_by INTEGER
                )
            """)
        else:  # PostgreSQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS songs (
                    id SERIAL PRIMARY KEY,
                    titre TEXT NOT NULL,
                    artiste TEXT NOT NULL,
                    album TEXT,
                    genre TEXT NOT NULL DEFAULT '',
                    is_favorite BOOLEAN DEFAULT FALSE,
                    audio_file TEXT,
                    cover_file TEXT,
                    created_by INTEGER
                )
            """)
        
        # Create playlists table
        if DB_ENGINE == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS playlists (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nom TEXT NOT NULL UNIQUE
                )
            """)
        else:  # PostgreSQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS playlists (
                    id SERIAL PRIMARY KEY,
                    nom TEXT NOT NULL UNIQUE
                )
            """)
        
        # Create playlist_songs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlist_songs (
                playlist_id INTEGER NOT NULL,
                song_id INTEGER NOT NULL,
                position INTEGER DEFAULT 0,
                PRIMARY KEY (playlist_id, song_id),
                FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
                FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE CASCADE
            )
        """)
        
        # Create users table
        if DB_ENGINE == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    is_admin BOOLEAN DEFAULT FALSE,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        else:  # PostgreSQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    is_admin BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        # Create user_favorites table
        if DB_ENGINE == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_favorites (
                    user_id INTEGER NOT NULL,
                    song_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, song_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE CASCADE
                )
            """)
        else:  # PostgreSQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_favorites (
                    user_id INTEGER NOT NULL,
                    song_id INTEGER NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, song_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE CASCADE
                )
            """)
        
        # Apply migrations for songs table
        song_columns = _get_table_columns(cursor, "songs")
        
        # Add missing columns if needed
        if "genre" not in song_columns:
            exec_sql(cursor, "ALTER TABLE songs ADD COLUMN genre TEXT NOT NULL DEFAULT ''")
        
        if "audio_file" not in song_columns:
            exec_sql(cursor, "ALTER TABLE songs ADD COLUMN audio_file TEXT")
        
        if "cover_file" not in song_columns:
            exec_sql(cursor, "ALTER TABLE songs ADD COLUMN cover_file TEXT")
        
        if "created_by" not in song_columns:
            exec_sql(cursor, "ALTER TABLE songs ADD COLUMN created_by INTEGER")
        
        # Remove legacy columns (SQLite only - PostgreSQL doesn't support DROP COLUMN the same way)
        if DB_ENGINE == "sqlite":
            for legacy_column in ("humeur", "duree", "ecoutes", "derniere_ecoute", "annee", "lyrics"):
                if legacy_column in song_columns:
                    cursor.execute(f'ALTER TABLE songs DROP COLUMN "{legacy_column}"')
        
        # Migration: remove demo songs (104-123)
        migration_name = "remove_seeded_demo_songs_v1"
        if not _migration_applied(cursor, migration_name):
            exec_sql(cursor, "DELETE FROM songs WHERE id BETWEEN 104 AND 123")
            exec_sql(cursor, "INSERT INTO app_migrations (name) VALUES (?)", (migration_name,))
        
        # Migration: add multi-user schema (already created above, just mark as applied)
        migration_name = "add_multiuser_schema_v1"
        if not _migration_applied(cursor, migration_name):
            exec_sql(cursor, "INSERT INTO app_migrations (name) VALUES (?)", (migration_name,))
        
        conn.commit()
