"""Tests for authentication routes."""

import os
import sqlite3
import tempfile
import unittest
import sys
import uuid
from werkzeug.security import generate_password_hash
from tests.db_utils import bind_database, restore_database

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestAuthRoutes(unittest.TestCase):
    """Test authentication-related routes."""
    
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
    
    def _create_test_user(self, password="password123"):
        """Helper to create a test user with unique username."""
        username = f"testuser_{uuid.uuid4().hex[:8]}"
        from musicverse.core.repository import create_user
        password_hash = generate_password_hash(password)
        return create_user(username, f"{username}@example.com", password_hash), username
    
    def _login_user(self, username, password="password123"):
        """Helper to login a user via the test client."""
        response = self.client.post('/auth/login', data={
            'username': username,
            'password': password
        }, follow_redirects=True)
        return response
    
    def setUp(self):
        """Clean database and session before each test."""
        self._clean_db()
        self._logout()
    
    def test_login_page_get(self):
        """Test GET request to login page."""
        response = self.client.get('/auth/login')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'connecter', response.data.lower())  # Partial match for "Se connecter"
    
    def test_login_page_post_success(self):
        """Test POST request to login with valid credentials."""
        # First, create a user
        _, username = self._create_test_user()
        
        # Now try to login
        response = self.client.post('/auth/login', data={
            'username': username,
            'password': 'password123'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        # After login, should NOT show login form
        self.assertNotIn(b'connecter', response.data.lower())
    
    def test_login_page_post_invalid(self):
        """Test POST request to login with invalid credentials."""
        response = self.client.post('/auth/login', data={
            'username': 'nonexistent',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        # Should show error message - check for partial match
        self.assertIn(b'identifiants incorrects', response.data.lower())
    
    def test_login_page_post_empty(self):
        """Test POST request to login with empty credentials."""
        response = self.client.post('/auth/login', data={
            'username': '',
            'password': ''
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
    
    def test_register_page_get(self):
        """Test GET request to register page."""
        response = self.client.get('/auth/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'inscrire', response.data.lower())  # Partial match for "S'inscrire"
    
    def test_register_page_post_success(self):
        """Test POST request to register with valid data."""
        response = self.client.post('/auth/register', data={
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        # After successful registration, should redirect to login
        self.assertIn(b'connecter', response.data.lower())
    
    def test_register_page_post_password_mismatch(self):
        """Test POST request to register with mismatched passwords."""
        response = self.client.post('/auth/register', data={
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'password123',
            'confirm_password': 'different123'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'mots de passe ne correspondent pas', response.data.lower())
    
    def test_register_page_post_empty(self):
        """Test POST request to register with empty data."""
        response = self.client.post('/auth/register', data={
            'username': '',
            'email': '',
            'password': '',
            'confirm_password': ''
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
    
    def test_register_page_post_existing_username(self):
        """Test POST request to register with existing username."""
        # First, create a user
        username = f"existing_{uuid.uuid4().hex[:8]}"
        from musicverse.core.repository import create_user
        password_hash = generate_password_hash("password123")
        create_user(username, f"{username}@example.com", password_hash)
        
        # Now try to register with same username
        response = self.client.post('/auth/register', data={
            'username': username,
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Nom d', response.data)  # Partial match for "Nom d'utilisateur"
    
    def test_logout_route(self):
        """Test logout route."""
        # First, create and login a user
        _, username = self._create_test_user()
        self._login_user(username)
        
        # Now logout (must be POST)
        response = self.client.post('/auth/logout', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        # After logout, should see login or home page
        self.assertIn(b'connecter', response.data.lower())


if __name__ == "__main__":
    unittest.main()
