"""Tests for database initialization and migrations."""

import os
import sqlite3
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from musicverse.core.database import init_db, get_db_connection, DB_PATH


class TestDatabaseSchema(unittest.TestCase):
    """Test database schema creation and validation."""
    
    def setUp(self):
        """Set up a temporary database for each test."""
        # Create a temporary file for the database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        
        # Override DB_PATH for this test
        self.original_db_path = os.environ.get("MUSICVERSE_DB_PATH")
        os.environ["MUSICVERSE_DB_PATH"] = self.temp_db.name
        
        # Re-initialize the database
        init_db()
    
    def tearDown(self):
        """Clean up the temporary database."""
        # Restore original DB_PATH
        if self.original_db_path:
            os.environ["MUSICVERSE_DB_PATH"] = self.original_db_path
        else:
            os.environ.pop("MUSICVERSE_DB_PATH", None)
        
        # Close and remove the temp database
        try:
            os.unlink(self.temp_db.name)
        except OSError:
            pass
    
    def test_tables_exist(self):
        """Test that all required tables are created."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row["name"] for row in cursor.fetchall()]
            
            required_tables = ['songs', 'playlists', 'playlist_songs', 'app_migrations', 'users', 'user_favorites']
            for table in required_tables:
                self.assertIn(table, tables, f"Table {table} should exist")
    
    def test_songs_table_schema(self):
        """Test that the songs table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(songs)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['id', 'titre', 'artiste', 'album', 'genre', 'is_favorite', 'audio_file', 'cover_file', 'created_by']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in songs table")
    
    def test_playlists_table_schema(self):
        """Test that the playlists table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(playlists)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['id', 'nom']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in playlists table")
    
    def test_playlist_songs_table_schema(self):
        """Test that the playlist_songs table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(playlist_songs)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['playlist_id', 'song_id', 'position']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in playlist_songs table")
    
    def test_users_table_schema(self):
        """Test that the users table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(users)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['id', 'username', 'email', 'password_hash', 'is_admin', 'created_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in users table")
    
    def test_user_favorites_table_schema(self):
        """Test that the user_favorites table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(user_favorites)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['user_id', 'song_id', 'created_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in user_favorites table")
    
    def test_foreign_keys_enabled(self):
        """Test that foreign keys are enabled on connections."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys")
        result = cursor.fetchone()
        self.assertEqual(result["foreign_keys"], 1, "Foreign keys should be enabled")
        conn.close()
    
    def test_migrations_table_schema(self):
        """Test that the app_migrations table has all required columns."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(app_migrations)")
            columns = {row["name"]: row for row in cursor.fetchall()}
            
            required_columns = ['name', 'applied_at']
            for col in required_columns:
                self.assertIn(col, columns, f"Column {col} should exist in app_migrations table")


class TestDatabaseConnection(unittest.TestCase):
    """Test database connection behavior."""
    
    def setUp(self):
        """Set up a temporary database for each test."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        
        self.original_db_path = os.environ.get("MUSICVERSE_DB_PATH")
        os.environ["MUSICVERSE_DB_PATH"] = self.temp_db.name
        
        init_db()
    
    def tearDown(self):
        """Clean up the temporary database."""
        if self.original_db_path:
            os.environ["MUSICVERSE_DB_PATH"] = self.original_db_path
        else:
            os.environ.pop("MUSICVERSE_DB_PATH", None)
        
        try:
            os.unlink(self.temp_db.name)
        except OSError:
            pass
    
    def test_row_factory(self):
        """Test that row factory returns dict-like objects."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO songs (titre, artiste, genre) VALUES (?, ?, ?)", 
                          ("Test Song", "Test Artist", "Test Genre"))
            cursor.execute("SELECT * FROM songs WHERE titre = ?", ("Test Song",))
            row = cursor.fetchone()
            
            self.assertIsNotNone(row)
            # Check that we can access by column name
            self.assertEqual(row["titre"], "Test Song")
            self.assertEqual(row["artiste"], "Test Artist")


if __name__ == "__main__":
    unittest.main()
