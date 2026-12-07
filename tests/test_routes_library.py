"""Tests for library (songs) routes."""

import os
import sqlite3
import tempfile
import unittest
import sys
import json
import uuid
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestLibraryRoutes(unittest.TestCase):
    """Test library-related routes."""
    
    @classmethod
    def setUpClass(cls):
        """Create a temporary database for this test class."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        
        # Set environment variable BEFORE importing anything
        os.environ['MUSICVERSE_DB_PATH'] = cls.temp_db_name
        # Set a fixed secret key for testing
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
        # Clean environment
        if 'MUSICVERSE_DB_PATH' in os.environ:
            del os.environ['MUSICVERSE_DB_PATH']
        if 'MUSICVERSE_SECRET_KEY' in os.environ:
            del os.environ['MUSICVERSE_SECRET_KEY']
    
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
    
    def _create_admin(self, username=None, password="admin123"):
        """Helper to create a test admin user with unique username."""
        if username is None:
            username = f"adminuser_{uuid.uuid4().hex[:8]}"
        else:
            username = f"{username}_{uuid.uuid4().hex[:8]}"
        from musicverse.core.repository import create_user
        from musicverse.core.database import get_db_connection
        password_hash = generate_password_hash(password)
        user = create_user(username, f"{username}@example.com", password_hash)
        # Update user to be admin
        conn = get_db_connection()
        conn.execute("UPDATE users SET is_admin = 1 WHERE username = ?", (username,))
        conn.commit()
        return user, username
    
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
    
    def test_library_page_get_authenticated(self):
        """Test GET request to library page."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.get('/library/', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Biblioth', response.data)  # Partial match for "Bibliothèque musicale"
    
    def test_library_page_get_unauthenticated(self):
        """Test GET request to library page without authentication - should redirect."""
        response = self.client.get('/library/', follow_redirects=False)
        self.assertEqual(response.status_code, 302)  # Redirect to login
        self.assertTrue('/auth/login' in response.location)
    
    def test_add_song_get_unauthenticated(self):
        """Test GET request to add song page without authentication."""
        response = self.client.get('/library/add_song', follow_redirects=False)
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_add_song_get_authenticated_non_admin(self):
        """Test GET request to add song page as non-admin - should return 403."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.get('/library/add_song', follow_redirects=False)
        # Non-admin users get 403 Forbidden
        self.assertEqual(response.status_code, 403)
    
    def test_add_song_post_success(self):
        """Test POST request to add a song."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        response = self.client.post('/library/add_song', data={
            'titre': 'Test Song',
            'artiste': 'Test Artist',
            'album': 'Test Album',
            'genre': 'Rock'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Song', response.data)
    
    def test_add_song_post_empty(self):
        """Test POST request to add a song with empty data."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        response = self.client.post('/library/add_song', data={
            'titre': '',
            'artiste': '',
            'album': '',
            'genre': ''
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 400)
    
    def test_edit_song_get(self):
        """Test GET request to edit song page."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        from musicverse.core.services import create_song
        song = create_song("Test Song", "Test Artist", None, "Rock")
        
        response = self.client.get(f'/library/edit_song/{song.id}', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Modifier la chanson', response.data)
    
    def test_edit_song_get_not_found(self):
        """Test GET request to edit non-existent song - should redirect."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        response = self.client.get('/library/edit_song/999', follow_redirects=False)
        # Should redirect to library with flash message
        self.assertEqual(response.status_code, 302)
    
    def test_edit_song_post_success(self):
        """Test POST request to edit a song."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        from musicverse.core.services import create_song
        song = create_song("Original Song", "Test Artist", None, "Rock")
        
        response = self.client.post(f'/library/edit_song/{song.id}', data={
            'titre': 'Updated Song',
            'artiste': 'Test Artist',
            'album': 'Test Album',
            'genre': 'Pop'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Updated Song', response.data)
    
    def test_delete_song(self):
        """Test deleting a song."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        from musicverse.core.services import create_song
        song = create_song("Delete Me", "Test Artist", None, "Rock")
        
        response = self.client.post(f'/library/delete_song/{song.id}', follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
    
    def test_delete_song_not_found(self):
        """Test deleting a non-existent song."""
        _, username = self._create_admin()
        self._login_user(username, "admin123")
        
        response = self.client.post('/library/delete_song/999', follow_redirects=True)
        self.assertEqual(response.status_code, 404)
    
    def test_search_song(self):
        """Test searching for songs."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_song
        create_song("Rock Song", "Rock Artist", None, "Rock")
        create_song("Pop Song", "Pop Artist", None, "Pop")
        
        response = self.client.get('/library/search?q=Rock', follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Rock Song', response.data)
    
    def test_toggle_favorite(self):
        """Test toggling a song as favorite."""
        _, username = self._create_user()
        self._login_user(username)
        
        from musicverse.core.services import create_song
        song = create_song("Test Song", "Test Artist", None, "Rock")
        
        response = self.client.post(f'/library/toggle_favorite/{song.id}')
        
        self.assertEqual(response.status_code, 200)
        # Check that the response contains JSON with success
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('is_favorite', data)
    
    def test_toggle_favorite_not_found(self):
        """Test toggling a non-existent song as favorite."""
        _, username = self._create_user()
        self._login_user(username)
        
        response = self.client.post('/library/toggle_favorite/999', follow_redirects=True)
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
