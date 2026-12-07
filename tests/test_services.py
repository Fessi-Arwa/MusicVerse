"""Tests for business logic services."""

import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def create_test_connection(temp_db_name):
    """Create a connection function for a temp database."""
    def get_connection():
        conn = sqlite3.connect(temp_db_name)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn
    return get_connection


def init_test_db(temp_db_name):
    """Initialize a test database."""
    get_conn = create_test_connection(temp_db_name)
    with patch('musicverse.core.database.get_db_connection', side_effect=get_conn):
        from musicverse.core.database import init_db
        init_db()


def clean_test_db(temp_db_name):
    """Clean all data from a test database."""
    conn = sqlite3.connect(temp_db_name)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_favorites")
    cursor.execute("DELETE FROM playlist_songs")
    cursor.execute("DELETE FROM playlists")
    cursor.execute("DELETE FROM songs")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM app_migrations")
    conn.commit()
    conn.close()


class TestServices(unittest.TestCase):
    """Test services layer operations."""
    
    @classmethod
    def setUpClass(cls):
        """Create a temporary database for this test class."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        init_test_db(cls.temp_db_name)
    
    @classmethod
    def tearDownClass(cls):
        """Clean up the temporary database."""
        try:
            os.unlink(cls.temp_db_name)
        except OSError:
            pass
    
    def setUp(self):
        """Clean all data before each test."""
        clean_test_db(self.temp_db_name)
    
    def run_repo_call(self, func, *args, **kwargs):
        """Run a function with patched database connection."""
        get_conn = create_test_connection(self.temp_db_name)
        with patch('musicverse.core.repository.get_db_connection', side_effect=get_conn):
            return func(*args, **kwargs)
    
    def test_search_songs(self):
        """Test searching songs through service layer."""
        from musicverse.core.services import search_songs, create_song
        self.run_repo_call(create_song, titre="Rock Song", artiste="Rock Artist", album=None, genre="Rock")
        self.run_repo_call(create_song, titre="Pop Song", artiste="Pop Artist", album=None, genre="Pop")
        
        results = self.run_repo_call(search_songs, "Rock")
        self.assertGreaterEqual(len(results), 1)
    
    def test_get_all_songs_service(self):
        """Test getting all songs through service layer."""
        from musicverse.core.services import get_all_songs_service, create_song
        self.run_repo_call(create_song, titre="Song 1", artiste="Artist 1", album=None, genre="Rock")
        self.run_repo_call(create_song, titre="Song 2", artiste="Artist 2", album=None, genre="Pop")
        
        songs = self.run_repo_call(get_all_songs_service)
        self.assertEqual(len(songs), 2)
    
    def test_get_favorites(self):
        """Test getting favorite songs through service layer."""
        from musicverse.core.services import get_favorites, create_song, toggle_favorite
        song = self.run_repo_call(create_song, titre="Test Song", artiste="Test Artist", album=None, genre="Rock")
        
        # Toggle to favorite
        self.run_repo_call(toggle_favorite, song.id)
        
        favorites = self.run_repo_call(get_favorites)
        self.assertEqual(len(favorites), 1)
    
    def test_create_song(self):
        """Test creating a song through service layer."""
        from musicverse.core.services import create_song
        song = self.run_repo_call(create_song,
            titre="Test Song",
            artiste="Test Artist",
            album="Test Album",
            genre="Rock"
        )
        
        self.assertIsNotNone(song.id)
        self.assertEqual(song.titre, "Test Song")
    
    def test_create_song_validation(self):
        """Test song creation validation."""
        from musicverse.core.services import create_song
        with self.assertRaises(ValueError):
            self.run_repo_call(create_song, titre="", artiste="Artist", genre="Rock")
        
        with self.assertRaises(ValueError):
            self.run_repo_call(create_song, titre="Title", artiste="", genre="Rock")
        
        with self.assertRaises(ValueError):
            self.run_repo_call(create_song, titre="Title", artiste="Artist", genre="")
    
    def test_update_song(self):
        """Test updating a song through service layer."""
        from musicverse.core.services import create_song, update_song
        song = self.run_repo_call(create_song, titre="Original", artiste="Artist", album=None, genre="Rock")
        
        updated = self.run_repo_call(update_song,
            song_id=song.id,
            titre="Updated",
            artiste="Artist",
            album=None,
            genre="Rock"
        )
        
        self.assertEqual(updated.titre, "Updated")
    
    def test_delete_song(self):
        """Test deleting a song through service layer."""
        from musicverse.core.services import create_song, delete_song, get_all_songs_service
        song = self.run_repo_call(create_song, titre="Test Song", artiste="Test Artist", album=None, genre="Rock")
        
        self.run_repo_call(delete_song, song.id)
        
        all_songs = self.run_repo_call(get_all_songs_service)
        self.assertEqual(len([s for s in all_songs if s.id == song.id]), 0)
    
    def test_delete_song_not_found(self):
        """Test deleting a non-existent song."""
        from musicverse.core.services import delete_song
        with self.assertRaises(ValueError):
            self.run_repo_call(delete_song, 999)
    
    def test_create_playlist_service(self):
        """Test creating a playlist through service layer."""
        from musicverse.core.services import create_playlist_service
        playlist = self.run_repo_call(create_playlist_service, "Test Playlist")
        
        self.assertIsNotNone(playlist.id)
        self.assertEqual(playlist.nom, "Test Playlist")
    
    def test_create_playlist_validation(self):
        """Test playlist creation validation."""
        from musicverse.core.services import create_playlist_service
        with self.assertRaises(ValueError):
            self.run_repo_call(create_playlist_service, "")
        
        with self.assertRaises(ValueError):
            self.run_repo_call(create_playlist_service, "   ")


if __name__ == "__main__":
    unittest.main()
