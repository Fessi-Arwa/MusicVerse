"""SQLite database management for MusicVerse.

Handles database connections, schema initialization, and migrations.
"""
import os
import sqlite3

from .models import Song, Playlist, PlaylistSong, User, UserFavorite


# Database path: MusicVerse/musicverse.db (at repository root)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_PATH = os.path.join(REPO_ROOT, "musicverse.db")
DB_PATH = os.path.abspath(os.environ.get("MUSICVERSE_DB_PATH") or DEFAULT_DB_PATH)

def get_db_connection():
    """Get a database connection with foreign keys enabled.
    
    Foreign keys are activated for each connection to ensure
    referential integrity (e.g., CASCADE deletes).
    """
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize tables and apply one-time migrations without demo songs.
    
    Creates the directory for the database file if it doesn't exist.
    The songs table remains empty until the user adds tracks.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS songs (
                id INTEGER PRIMARY KEY,
                titre TEXT NOT NULL,
                artiste TEXT NOT NULL,
                album TEXT,
                genre TEXT NOT NULL DEFAULT '',
                is_favorite BOOLEAN DEFAULT FALSE,
                audio_file TEXT,
                cover_file TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL UNIQUE
            )
        """)
        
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

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_migrations (
                name TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Users table for multi-user support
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

        # User favorites table for per-user favorites (is_favorite column on songs remains for backward compatibility)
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

        # Remove legacy catalog/statistics columns. Genre is retained as a
        # supported catalog field. This migration preserves
        # song IDs, favorites, playlist links, and local media references.
        song_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(songs)")}
        for legacy_column in ("humeur", "duree", "ecoutes", "derniere_ecoute", "annee", "lyrics"):
            if legacy_column in song_columns:
                cursor.execute(f'ALTER TABLE songs DROP COLUMN "{legacy_column}"')
        song_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(songs)")}
        if "genre" not in song_columns:
            cursor.execute("ALTER TABLE songs ADD COLUMN genre TEXT NOT NULL DEFAULT ''")
        song_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(songs)")}
        if "audio_file" not in song_columns:
            cursor.execute("ALTER TABLE songs ADD COLUMN audio_file TEXT")
        if "cover_file" not in song_columns:
            cursor.execute("ALTER TABLE songs ADD COLUMN cover_file TEXT")
        
        # Add created_by column for multi-user support (nullable for backward compatibility)
        song_columns = {row["name"] for row in cursor.execute("PRAGMA table_info(songs)")}
        if "created_by" not in song_columns:
            cursor.execute("ALTER TABLE songs ADD COLUMN created_by INTEGER")
        
        # Remove the fixed demonstration tracks once. User-created songs and
        # their media references remain in place; playlist links cascade away.
        migration_name = "remove_seeded_demo_songs_v1"
        already_applied = cursor.execute(
            "SELECT 1 FROM app_migrations WHERE name = ?", (migration_name,)
        ).fetchone()
        if not already_applied:
            cursor.execute("DELETE FROM songs WHERE id BETWEEN 104 AND 123")
            cursor.execute("INSERT INTO app_migrations (name) VALUES (?)", (migration_name,))

        # Multi-user schema migration: add users, user_favorites tables (no data migration)
        # This migration is idempotent and safe to run multiple times
        migration_name = "add_multiuser_schema_v1"
        already_applied = cursor.execute(
            "SELECT 1 FROM app_migrations WHERE name = ?", (migration_name,)
        ).fetchone()
        if not already_applied:
            # Tables already created above with IF NOT EXISTS, just mark migration as applied
            cursor.execute("INSERT INTO app_migrations (name) VALUES (?)", (migration_name,))
        
        conn.commit()
