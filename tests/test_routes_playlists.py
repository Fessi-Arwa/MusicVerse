"""Tests for playlist routes."""

import os
import sqlite3
import tempfile
import unittest
import sys
import json
import uuid
from werkzeug.security import generate_password_hash
from tests.db_utils import bind_database, restore_database

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestPlaylistRoutes(unittest.TestCase):
    """Test playlist-related routes."""
    
    @staticmethod
    def _unique_name(prefix='playlist'):
        """Generate a unique name for testing."""
        return f"{prefix}_{uuid.uuid4().hex[:8]}"
    
    @classmethod
    def setUpClass(cls):
        """Create a temporary database for this test class."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        cls.original_db_path = bind_database(cls.temp_db_name)
        # Set a fixed secret key for testing
        cls.original_secret_key = os.environ.get('MUSICVERSE_SECRET_KEY')
        os.environ['MUSICVERSE_SECRET_KEY'] = 'test_secret_key_12345'
        
        # Now import after setting environment
        from musicverse.core.database import init_db
        from musicverse.app import create_app
        
        # Initialize the test database
        init_db()
        
        # Create app with test database
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False  # Disable CSRF for testing
        cls.client = cls.app.test_client()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up the temporary database."""
        try:
            os.unlink(cls.temp_db_name)
        except OSError:
            pass
        restore_database(cls.original_db_path)
        if cls.original_secret_key is None:
            del os.environ['MUSICVERSE_SECRET_KEY']
        else:
            os.environ['MUSICVERSE_SECRET_KEY'] = cls.original_secret_key
    
    def _clean_db(self):
        """Clean all data from the test database."""
        conn = sqlite3.connect(self.temp_db_name)
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.cursor()
        
        # Check if tables exist before trying to delete
        tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        existing_tables = [t[0] for t in tables]
        
        for table in ['user_favorites', 'playlist_songs', 'playlists', 'songs', 'users', 'app_migrations']:
            if table in existing_tables:
                cursor.execute(f"DELETE FROM {table}")
        
        conn.commit()
        conn.close()
    
    def _logout(self):
        """Helper to logout any existing session."""
        with self.client.session_transaction() as sess:
            sess.clear()
        # Also logout via route
        self.client.post('/auth/logout', follow_redirects=True)
    
    def _create_user(self, username=None, password="password123"):
        """Helper to create a test user with unique username."""
        if username is None:
            username = f"testuser_{uuid.uuid4().hex[:8]}"
        else:
            username = f"{username}_{uuid.uuid4().hex[:8]}"
        from musicverse.core.repository import create_user
        password_hash = generate_password_hash(password)
        return create_user(username, f"{username}@example.com", password_hash), username
    
    def _login_user(self, username, password="password123"):
        """Helper to login a user via the test client."""
        response = self.client.post('/auth/login', data={
            'username': username,
            'password': password
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        return response
    
    def setUp(self):
        """Clean database and session before each test."""
        self._clean_db()
        self._logout()
    
    def test_playlists_page_get_unauthenticated(self):
        """Test GET request to playlists page without authentication."""
        response = self.client.get('/playlists/', follow_redirects=False)
        self.assertEqual(response.status_code, 302)  # Redirect to login
        self.assertTrue('/auth/login' in response.location)
    
    def test_playlists_page_get_authenticated(self):
        """Test GET request to playlists page."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.get('/playlists/', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Playlists', response.data)
    
    def test_create_playlist_post_success(self):
        """Test POST request to create a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        playlist_name = self._unique_name('playlist')
        response = self.client.post('/playlists/create', data={
            'name': playlist_name
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(playlist_name.encode(), response.data)
    
    def test_create_playlist_post_empty(self):
        """Test POST request to create a playlist with empty name."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.post('/playlists/create', data={
            'name': ''
        }, follow_redirects=True)
        
        # Empty name should fail and redirect back
        self.assertEqual(response.status_code, 200)
    
    def test_edit_playlist_get(self):
        """Test GET request to edit playlist page."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_playlist_service
        playlist = create_playlist_service(self._unique_name('playlist'))
        
        response = self.client.get(f'/playlists/{playlist.id}/edit', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Modifier la playlist', response.data)
    
    def test_edit_playlist_get_not_found(self):
        """Test GET request to edit non-existent playlist - should redirect."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.get('/playlists/999/edit', follow_redirects=False)
        # Should redirect to playlists list with flash message
        self.assertEqual(response.status_code, 302)
    
    def test_edit_playlist_post_success(self):
        """Test POST request to edit a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_playlist_service
        playlist = create_playlist_service(self._unique_name('playlist'))
        updated_name = self._unique_name('playlist')
        
        response = self.client.post(f'/playlists/{playlist.id}/edit', data={
            'name': updated_name
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(updated_name.encode(), response.data)
    
    def test_delete_playlist(self):
        """Test deleting a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_playlist_service
        playlist_name = self._unique_name('delete')
        playlist = create_playlist_service(playlist_name)
        
        response = self.client.post(f'/playlists/{playlist.id}/delete')
        
        self.assertEqual(response.status_code, 200)
        # Check that the playlist was deleted
        data = json.loads(response.data)
        self.assertTrue(data['success'])
    
    def test_delete_playlist_not_found(self):
        """Test deleting a non-existent playlist - should return 400."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.post('/playlists/999/delete', follow_redirects=False)
        # delete_playlist_service raises ValueError for non-existent playlist
        self.assertEqual(response.status_code, 400)
    
    def test_view_playlist(self):
        """Test viewing a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_playlist_service, create_song, add_song_to_playlist_service
        playlist_name = self._unique_name('playlist')
        song_title = self._unique_name('song')
        playlist = create_playlist_service(playlist_name)
        song = create_song(song_title, "Test Artist", None, "Rock")
        add_song_to_playlist_service(playlist.id, song.id)
        
        response = self.client.get(f'/playlists/{playlist.id}', follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(playlist_name.encode(), response.data)
        self.assertIn(song_title.encode(), response.data)
    
    def test_view_playlist_not_found(self):
        """Test viewing non-existent playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.get('/playlists/999', follow_redirects=True)
        self.assertEqual(response.status_code, 404)
    
    def test_add_song_to_playlist(self):
        """Test adding a song to a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_song, create_playlist_service
        song_title = self._unique_name('song')
        song = create_song(song_title, "Test Artist", None, "Rock")
        playlist_name = self._unique_name('playlist')
        playlist = create_playlist_service(playlist_name)
        
        response = self.client.post(f'/playlists/{playlist.id}/add-song', data={
            'song_id': song.id
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(song_title.encode(), response.data)
    
    def test_remove_song_from_playlist(self):
        """Test removing a song from a playlist."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_song, create_playlist_service, add_song_to_playlist_service
        song_title = self._unique_name('song')
        song = create_song(song_title, "Test Artist", None, "Rock")
        playlist_name = self._unique_name('playlist')
        playlist = create_playlist_service(playlist_name)
        add_song_to_playlist_service(playlist.id, song.id)
        
        response = self.client.post(f'/playlists/{playlist.id}/remove-song/{song.id}', follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
