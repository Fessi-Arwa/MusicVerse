"""Tests for home and navigation routes."""

import os
import sqlite3
import tempfile
import unittest
import sys
import uuid
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestHomeRoutes(unittest.TestCase):
    """Test home and navigation routes."""
    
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
    
    def _create_and_login_user(self, username=None, password="password123"):
        """Helper to create and login a test user with unique username."""
        if username is None:
            username = f"testuser_{uuid.uuid4().hex[:8]}"
        else:
            username = f"{username}_{uuid.uuid4().hex[:8]}"
        from musicverse.core.repository import create_user
        password_hash = generate_password_hash(password)
        create_user(username, f"{username}@example.com", password_hash)
        response = self.client.post('/auth/login', data={
            'username': username,
            'password': password
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        return username
    
    def setUp(self):
        """Clean database and session before each test."""
        self._clean_db()
        self._logout()
    
    def test_home_page_get_unauthenticated(self):
        """Test GET request to home page without authentication - should redirect to login."""
        response = self.client.get('/', follow_redirects=False)
        # With @login_required on home route, unauthenticated users are redirected
        # Flask-Login redirects to login page by default
        self.assertEqual(response.status_code, 302)  # Redirect
        self.assertTrue('/auth/login' in response.location)
    
    def test_home_page_get_authenticated(self):
        """Test GET request to home page with authentication."""
        self._create_and_login_user()
        
        # Now access home
        response = self.client.get('/', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        # Home page should show dashboard content
        self.assertIn(b'MusicVerse', response.data)
    
    def test_favorites_page_get_authenticated(self):
        """Test GET request to favorites page (via playlists blueprint)."""
        self._create_and_login_user()
        
        response = self.client.get('/playlists/favorites', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Favoris', response.data)
    
    def test_playlist_detail_authenticated(self):
        """Test viewing playlist details."""
        self._create_and_login_user()
        
        from musicverse.core.services import create_playlist_service
        import uuid
        playlist_name = f"playlist_{uuid.uuid4().hex[:8]}"
        playlist = create_playlist_service(playlist_name)
        
        response = self.client.get(f'/playlists/{playlist.id}', follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(playlist_name.encode(), response.data)
    
    def test_playlist_detail_not_found(self):
        """Test viewing non-existent playlist details."""
        self._create_and_login_user()
        
        response = self.client.get('/playlists/999', follow_redirects=True)
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
