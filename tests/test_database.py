"""Tests for database initialization and migrations.

Supports both SQLite and PostgreSQL databases.
"""

import os
import sqlite3
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from musicverse.core.database import (
    init_db, get_db_connection, DB_PATH, DB_ENGINE,
    exec_sql, _table_exists, _get_table_columns
)
from tests.db_utils import bind_database, restore_database


class TestDatabaseSchema(unittest.TestCase):
    """Test database schema creation and validation."""
    
    def setUp(self):
        """Set up a temporary database for each test."""
        # Create a temporary file for the database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        self.original_db_path = bind_database(self.temp_db.name)
        init_db()
    
    def tearDown(self):
        """Clean up the temporary database."""
        restore_database(self.original_db_path)
        try:
            os.unlink(self.temp_db.name)
        except OSError:
            pass
    
    def test_tables_exist(self):
        """Test that all required tables are created."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            required_tables = ['songs', 'playlists', 'playlist_songs', 'app_migrations', 'users', 'user_favorites']
            for table in required_tables:
                self.assertTrue(_table_exists(cursor, table), f"Table {table} should exist")
    
    def test_songs_table_schema(self):
        """Test that the songs table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "songs")
            
            required_columns = ['id', 'titre', 'artiste', 'album', 'genre', 'is_favorite', 'audio_file', 'cover_file', 'created_by']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in songs table")
    
    def test_playlists_table_schema(self):
        """Test that the playlists table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "playlists")
            
            required_columns = ['id', 'nom']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in playlists table")
    
    def test_playlist_songs_table_schema(self):
        """Test that the playlist_songs table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "playlist_songs")
            
            required_columns = ['playlist_id', 'song_id', 'position']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in playlist_songs table")
    
    def test_users_table_schema(self):
        """Test that the users table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "users")
            
            required_columns = ['id', 'username', 'email', 'password_hash', 'is_admin', 'created_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in users table")
    
    def test_user_favorites_table_schema(self):
        """Test that the user_favorites table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "user_favorites")
            
            required_columns = ['user_id', 'song_id', 'created_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in user_favorites table")
    
    def test_migrations_table_schema(self):
        """Test that the app_migrations table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            columns = _get_table_columns(cursor, "app_migrations")
            
            required_columns = ['name', 'applied_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in app_migrations table")


class TestDatabaseConnection(unittest.TestCase):
    """Test database connection behavior."""
    
    def setUp(self):
        """Set up a temporary database for each test."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        self.original_db_path = bind_database(self.temp_db.name)
        init_db()
    
    def tearDown(self):
        """Clean up the temporary database."""
        restore_database(self.original_db_path)
        try:
            os.unlink(self.temp_db.name)
        except OSError:
            pass
    
    def test_row_factory(self):
        """Test that row factory returns dict-like objects."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if DB_ENGINE == "sqlite":
                cursor.execute("INSERT INTO songs (titre, artiste, genre) VALUES (?, ?, ?)", 
                              ("Test Song", "Test Artist", "Test Genre"))
            else:
                exec_sql(cursor, "INSERT INTO songs (titre, artiste, genre) VALUES (?, ?, ?)", 
                        ("Test Song", "Test Artist", "Test Genre"))
            
            if DB_ENGINE == "sqlite":
                cursor.execute("SELECT * FROM songs WHERE titre = ?", ("Test Song",))
            else:
                exec_sql(cursor, "SELECT * FROM songs WHERE titre = ?", ("Test Song",))
            row = cursor.fetchone()
            
            self.assertIsNotNone(row)
            # Check that we can access by column name
            self.assertEqual(row["titre"], "Test Song")
            self.assertEqual(row["artiste"], "Test Artist")


class TestDatabaseEngine(unittest.TestCase):
    """Test database engine selection."""
    
    def setUp(self):
        """Set up a temporary database for each test."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        self.original_db_path = bind_database(self.temp_db.name)
        init_db()
    
    def tearDown(self):
        """Clean up the temporary database."""
        restore_database(self.original_db_path)
        try:
            os.unlink(self.temp_db.name)
        except OSError:
            pass
    
    def test_sqlite_engine_selected_by_default(self):
        """Test that SQLite is selected when no DATABASE_URL is set."""
        from musicverse.core.database import DB_ENGINE
        self.assertEqual(DB_ENGINE, "sqlite")
    
    def test_exec_sql_works_with_sqlite(self):
        """Test that exec_sql works with SQLite and returns dict-like rows."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            exec_sql(cursor, "INSERT INTO songs (titre, artiste, genre) VALUES (?, ?, ?)",
                    ("Test Song", "Test Artist", "Test Genre"))
            conn.commit()
            
            exec_sql(cursor, "SELECT * FROM songs WHERE titre = ?", ("Test Song",))
            row = cursor.fetchone()
            # Verify dict-like access works for both engines
            self.assertIsNotNone(row)
            self.assertEqual(row["titre"], "Test Song")
            self.assertEqual(row["artiste"], "Test Artist")
            self.assertEqual(row["genre"], "Test Genre")


if __name__ == "__main__":
    unittest.main()
