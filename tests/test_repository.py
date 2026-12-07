"""Tests for repository layer - simplified version."""

import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from musicverse.core.database import init_db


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


class TestSongRepository(unittest.TestCase):
    """Test song repository operations."""
    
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
        """Run a repository function with patched database connection."""
        get_conn = create_test_connection(self.temp_db_name)
        with patch('musicverse.core.repository.get_db_connection', side_effect=get_conn):
            return func(*args, **kwargs)
    
    def test_create_song(self):
        """Test creating a new song."""
        from musicverse.core.repository import create_song
        song = self.run_repo_call(create_song,
            titre="Test Song",
            artiste="Test Artist",
            album="Test Album",
            genre="Rock",
            created_by=1
        )
        
        self.assertIsNotNone(song.id)
        self.assertEqual(song.titre, "Test Song")
        self.assertEqual(song.artiste, "Test Artist")
        self.assertEqual(song.album, "Test Album")
        self.assertEqual(song.genre, "Rock")
        self.assertEqual(song.created_by, 1)
    
    def test_create_song_without_creator(self):
        """Test creating a song without a creator."""
        from musicverse.core.repository import create_song
        song = self.run_repo_call(create_song,
            titre="Test Song",
            artiste="Test Artist",
            album="Test Album",
            genre="Rock"
        )
        
        self.assertIsNotNone(song.id)
        self.assertIsNone(song.created_by)
    
    def test_get_all_songs_empty(self):
        """Test getting all songs from empty database."""
        from musicverse.core.repository import get_all_songs
        songs = self.run_repo_call(get_all_songs)
        self.assertEqual(len(songs), 0)
    
    def test_get_all_songs(self):
        """Test getting all songs."""
        from musicverse.core.repository import create_song, get_all_songs
        self.run_repo_call(create_song, titre="Song 1", artiste="Artist 1", album="Album 1", genre="Rock")
        self.run_repo_call(create_song, titre="Song 2", artiste="Artist 2", album="Album 2", genre="Pop")
        
        songs = self.run_repo_call(get_all_songs)
        self.assertEqual(len(songs), 2)
    
    def test_get_song_by_id(self):
        """Test getting a song by ID."""
        from musicverse.core.repository import create_song, get_song_by_id
        song = self.run_repo_call(create_song, titre="Test Song", artiste="Test Artist", album=None, genre="Rock")
        
        retrieved = self.run_repo_call(get_song_by_id, song.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.titre, "Test Song")
    
    def test_get_song_by_id_not_found(self):
        """Test getting a non-existent song."""
        from musicverse.core.repository import get_song_by_id
        self.assertIsNone(self.run_repo_call(get_song_by_id, 999))
    
    def test_update_song(self):
        """Test updating a song."""
        from musicverse.core.repository import create_song, update_song
        song = self.run_repo_call(create_song, titre="Original", artiste="Artist", album="Album", genre="Rock")
        
        updated = self.run_repo_call(update_song,
            song_id=song.id,
            titre="Updated Title",
            artiste="Updated Artist",
            album="Updated Album",
            genre="Pop"
        )
        
        self.assertIsNotNone(updated)
        self.assertEqual(updated.titre, "Updated Title")
    
    def test_delete_song(self):
        """Test deleting a song."""
        from musicverse.core.repository import create_song, delete_song, get_song_by_id
        song = self.run_repo_call(create_song, titre="Test Song", artiste="Test Artist", album=None, genre="Rock")
        
        result = self.run_repo_call(delete_song, song.id)
        self.assertTrue(result)
        self.assertIsNone(self.run_repo_call(get_song_by_id, song.id))


class TestPlaylistRepository(unittest.TestCase):
    """Test playlist repository operations."""
    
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
        """Run a repository function with patched database connection."""
        get_conn = create_test_connection(self.temp_db_name)
        with patch('musicverse.core.repository.get_db_connection', side_effect=get_conn):
            return func(*args, **kwargs)
    
    def test_create_playlist(self):
        """Test creating a new playlist."""
        from musicverse.core.repository import create_playlist
        playlist = self.run_repo_call(create_playlist, "Test Playlist")
        
        self.assertIsNotNone(playlist.id)
        self.assertEqual(playlist.nom, "Test Playlist")
    
    def test_get_all_playlists(self):
        """Test getting all playlists."""
        from musicverse.core.repository import create_playlist, get_all_playlists
        self.run_repo_call(create_playlist, "Playlist 1")
        self.run_repo_call(create_playlist, "Playlist 2")
        
        playlists = self.run_repo_call(get_all_playlists)
        self.assertEqual(len(playlists), 2)
    
    def test_delete_playlist(self):
        """Test deleting a playlist."""
        from musicverse.core.repository import create_playlist, delete_playlist, get_playlist_by_id
        playlist = self.run_repo_call(create_playlist, "Test Playlist")
        
        self.run_repo_call(delete_playlist, playlist.id)
        self.assertIsNone(self.run_repo_call(get_playlist_by_id, playlist.id))


class TestUserRepository(unittest.TestCase):
    """Test user repository operations."""
    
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
        """Run a repository function with patched database connection."""
        get_conn = create_test_connection(self.temp_db_name)
        with patch('musicverse.core.repository.get_db_connection', side_effect=get_conn):
            return func(*args, **kwargs)
    
    def test_create_user(self):
        """Test creating a new user."""
        from musicverse.core.repository import create_user
        user = self.run_repo_call(create_user,
            username="testuser",
            email="test@example.com",
            password_hash="hashed_password",
            is_admin=True
        )
        
        self.assertIsNotNone(user.id)
        self.assertEqual(user.username, "testuser")
        self.assertTrue(user.is_admin)
    
    def test_get_user_by_username(self):
        """Test getting a user by username."""
        from musicverse.core.repository import create_user, get_user_by_username
        self.run_repo_call(create_user,
            username="testuser",
            email="test@example.com",
            password_hash="hashed_password"
        )
        
        retrieved = self.run_repo_call(get_user_by_username, "testuser")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.username, "testuser")
    
    def test_delete_user(self):
        """Test deleting a user."""
        from musicverse.core.repository import create_user, delete_user, get_user_by_id
        user = self.run_repo_call(create_user,
            username="testuser",
            email="test@example.com",
            password_hash="hash"
        )
        
        result = self.run_repo_call(delete_user, user.id)
        self.assertTrue(result)
        self.assertIsNone(self.run_repo_call(get_user_by_id, user.id))


class TestUserFavoritesRepository(unittest.TestCase):
    """Test user favorites repository operations."""
    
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
        """Run a repository function with patched database connection."""
        get_conn = create_test_connection(self.temp_db_name)
        with patch('musicverse.core.repository.get_db_connection', side_effect=get_conn):
            return func(*args, **kwargs)
    
    def test_add_user_favorite(self):
        """Test adding a song to user's favorites."""
        from musicverse.core.repository import create_user, create_song, add_user_favorite, check_user_favorite
        user = self.run_repo_call(create_user,
            username="testuser",
            email="test@example.com",
            password_hash="hash"
        )
        song = self.run_repo_call(create_song, titre="Test Song", artiste="Test Artist", album=None, genre="Rock")
        
        self.run_repo_call(add_user_favorite, user.id, song.id)
        
        self.assertTrue(self.run_repo_call(check_user_favorite, user.id, song.id))
    
    def test_get_user_favorites(self):
        """Test getting all songs favorited by a user."""
        from musicverse.core.repository import create_user, create_song, add_user_favorite, get_user_favorites
        user = self.run_repo_call(create_user,
            username="testuser",
            email="test@example.com",
            password_hash="hash"
        )
        song1 = self.run_repo_call(create_song, titre="Song 1", artiste="Artist", album=None, genre="Rock")
        song2 = self.run_repo_call(create_song, titre="Song 2", artiste="Artist", album=None, genre="Pop")
        
        self.run_repo_call(add_user_favorite, user.id, song1.id)
        self.run_repo_call(add_user_favorite, user.id, song2.id)
        
        favorites = self.run_repo_call(get_user_favorites, user.id)
        self.assertEqual(len(favorites), 2)


if __name__ == "__main__":
    unittest.main()
