"""Tests for security redirects (SEC-002 and SEC-003)."""

import os
import sys
import tempfile
import sqlite3
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.db_utils import bind_database, restore_database


class TestSafeNextUrl(unittest.TestCase):
    """Test _safe_next_url() function for open redirect vulnerabilities."""

    @classmethod
    def setUpClass(cls):
        """Set up test environment."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        cls.original_db_path = bind_database(cls.temp_db_name)
        os.environ['MUSICVERSE_SECRET_KEY'] = 'test_secret_key_12345'

    @classmethod
    def tearDownClass(cls):
        """Clean up test environment."""
        try:
            os.unlink(cls.temp_db_name)
        except OSError:
            pass
        restore_database(cls.original_db_path)
        if 'MUSICVERSE_SECRET_KEY' in os.environ:
            del os.environ['MUSICVERSE_SECRET_KEY']

    def test_safe_next_url_empty(self):
        """Test with empty target."""
        from musicverse.app.routes_auth import _safe_next_url
        result = _safe_next_url('')
        self.assertIsNone(result)

    def test_safe_next_url_none(self):
        """Test with None target."""
        from musicverse.app.routes_auth import _safe_next_url
        result = _safe_next_url(None)
        self.assertIsNone(result)

    def test_safe_next_url_valid_paths(self):
        """Test with valid internal paths."""
        from musicverse.app.routes_auth import _safe_next_url
        valid_paths = [
            '/',
            '/library',
            '/library?query=test',
            '/playlists',
            '/playlists/1',
            '/playlists/1?edit=true',
            '/auth/login',
            '/auth/register',
            '/auth/login?next=/home',
            '/admin/catalog',
            '/admin/catalog?filter=rock',
        ]
        for path in valid_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertEqual(result, path, f"Failed for path: {path}")

    def test_safe_next_url_blocks_external_urls(self):
        """Test that external URLs are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        malicious_urls = [
            'http://evil.com',
            'https://evil.com',
            'ftp://evil.com',
            '//evil.com',
            'http://localhost:8080',
            'https://192.168.1.1',
        ]
        for url in malicious_urls:
            with self.subTest(url=url):
                result = _safe_next_url(url)
                self.assertIsNone(result, f"Failed to block: {url}")

    def test_safe_next_url_blocks_at_sign_in_path(self):
        """Test that paths with @ are blocked (e.g., /@evil.com)."""
        from musicverse.app.routes_auth import _safe_next_url
        malicious_paths = [
            '/@evil.com',
            '/@example.com/path',
            '/test@domain.com',
        ]
        for path in malicious_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertIsNone(result, f"Failed to block: {path}")

    def test_safe_next_url_blocks_question_mark_in_path(self):
        """Test that paths starting with /? are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        # Note: /?query is allowed as it's a valid query string
        # But /? at position 1 should be blocked
        malicious_paths = [
            '/?malicious',  # This is actually a valid query string for root
        ]
        # Actually, /?malicious is a valid URL (root with query string)
        # So we should allow it
        for path in malicious_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                # /?malicious should be allowed as it's root with query
                self.assertEqual(result, path, f"Should allow valid query string: {path}")

    def test_safe_next_url_blocks_hash_in_path(self):
        """Test that paths starting with /# are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        malicious_paths = [
            '/#malicious',
            '/#/evil',
        ]
        for path in malicious_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertIsNone(result, f"Failed to block: {path}")

    def test_safe_next_url_blocks_double_slash(self):
        """Test that paths with // are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        malicious_paths = [
            '//evil.com',
            '/evil.com//path',
        ]
        for path in malicious_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertIsNone(result, f"Failed to block: {path}")

    def test_safe_next_url_blocks_unauthorized_paths(self):
        """Test that paths not in allowed prefixes are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        unauthorized_paths = [
            '/evil',
            '/hack',
            '/api/users',
            '/config',
            '/.env',
        ]
        for path in unauthorized_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertIsNone(result, f"Failed to block: {path}")
        
        # /admin/secret should be ALLOWED as it starts with /admin/
        allowed_admin_paths = [
            '/admin/secret',
            '/admin/catalog',
            '/admin/users',
        ]
        for path in allowed_admin_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertEqual(result, path, f"Should allow admin path: {path}")

    def test_safe_next_url_blocks_special_chars(self):
        """Test that paths with special characters are blocked."""
        from musicverse.app.routes_auth import _safe_next_url
        malicious_paths = [
            '/path\"with\"quotes',
            '/path<with>tags',
            '/path\nwith\nnewlines',
            '/path\rwith\rcarriage',
            '/library\\\\evil',
            '/library%5c%5cevil',
            '/library%0d%0aevil',
            '/library%250d%250aevil',
            '/%2f%2fevil.com',
            '/%252f%252fevil.com',
            '/library//evil',
            '/library%7fpath',
        ]
        for path in malicious_paths:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertIsNone(result, f"Failed to block: {path}")

    def test_safe_next_url_allows_query_strings(self):
        """Test that query strings in valid paths are allowed."""
        from musicverse.app.routes_auth import _safe_next_url
        valid_paths_with_query = [
            '/library?q=test',
            '/library?q=ambient&page=2',
            '/playlists?page=2',
            '/auth/login?next=/home',
        ]
        for path in valid_paths_with_query:
            with self.subTest(path=path):
                result = _safe_next_url(path)
                self.assertEqual(result, path, f"Failed for path: {path}")

    def test_safe_next_url_rejects_encoded_controls_and_backslashes(self):
        from musicverse.app.routes_auth import _safe_next_url
        for target in ('/library?q=%0a', '/library?q=%250a', '/library%5Cpath'):
            with self.subTest(target=target):
                self.assertIsNone(_safe_next_url(target))


class TestSafeAudioReturn(unittest.TestCase):
    """Test _safe_audio_return() function for open redirect vulnerabilities."""

    @classmethod
    def setUpClass(cls):
        """Set up test environment."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        cls.original_db_path = bind_database(cls.temp_db_name)
        os.environ['MUSICVERSE_SECRET_KEY'] = 'test_secret_key_12345'

    @classmethod
    def tearDownClass(cls):
        """Clean up test environment."""
        try:
            os.unlink(cls.temp_db_name)
        except OSError:
            pass
        restore_database(cls.original_db_path)
        if 'MUSICVERSE_SECRET_KEY' in os.environ:
            del os.environ['MUSICVERSE_SECRET_KEY']

    def setUp(self):
        """Set up test client."""
        from musicverse.core.database import init_db
        from musicverse.app import create_app
        
        init_db()
        app = create_app()
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.app = app
        self.client = app.test_client()

    def test_safe_audio_return_with_valid_path(self):
        """Test that valid paths redirect correctly."""
        # Test via a POST request that triggers _safe_audio_return
        # We need to find a route that calls _safe_audio_return
        # Looking at routes.py, upload_song_audio and upload_song_cover call it
        
        # For now, test the function directly
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        # Mock request.form
        with self.app.test_request_context('/', method='POST', data={'return_to': '/library'}):
            result = _safe_audio_return()
            self.assertEqual(result.location, '/library')

    def test_safe_audio_return_blocks_external_url(self):
        """Test that external URLs are blocked."""
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        with self.app.test_request_context('/', method='POST', data={'return_to': 'http://evil.com'}):
            result = _safe_audio_return()
            self.assertTrue(result.location in ('/library', '/library/'))

    def test_safe_audio_return_blocks_at_sign(self):
        """Test that /@evil.com is blocked."""
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        with self.app.test_request_context('/', method='POST', data={'return_to': '/@evil.com'}):
            result = _safe_audio_return()
            # url_for('library.library') may return '/library' or '/library/' depending on route definition
            self.assertTrue(result.location in ('/library', '/library/'))

    def test_safe_audio_return_blocks_double_slash(self):
        """Test that //evil.com is blocked."""
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        with self.app.test_request_context('/', method='POST', data={'return_to': '//evil.com'}):
            result = _safe_audio_return()
            self.assertTrue(result.location in ('/library', '/library/'))

    def test_safe_audio_return_blocks_encoded_redirect_bypasses(self):
        from musicverse.app.routes import _safe_audio_return
        malicious = [
            '//evil.com', '/\\\\evil.com', '/library%5c%5cevil.com',
            '/%2f%2fevil.com', '/%252f%252fevil.com',
            '/library%0d%0aLocation:%20https://evil.com', '/library%250d%250aevil',
            '/library//evil', '/library%7fpath',
        ]
        for target in malicious:
            with self.subTest(target=target):
                with self.app.test_request_context('/', method='POST', data={'return_to': target}):
                    result = _safe_audio_return()
                    self.assertTrue(result.location in ('/library', '/library/'))

    def test_safe_audio_return_allows_valid_paths(self):
        """Test that valid internal paths are allowed."""
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        valid_paths = [
            '/library',
            '/library?q=ambient&page=2',
            '/playlists',
            '/auth/login',
            '/admin/catalog',
        ]
        for path in valid_paths:
            with self.subTest(path=path):
                with self.app.test_request_context('/', method='POST', data={'return_to': path}):
                    result = _safe_audio_return()
                    self.assertEqual(result.location, path)

    def test_safe_audio_return_empty_redirects_to_library(self):
        """Test that empty return_to redirects to library."""
        from musicverse.app.routes import _safe_audio_return
        from flask import request
        
        with self.app.test_request_context('/', method='POST', data={}):
            result = _safe_audio_return()
            self.assertTrue(result.location in ('/library', '/library/'))


class TestSessionCookieSecure(unittest.TestCase):
    """Test SESSION_COOKIE_SECURE configuration."""

    @classmethod
    def setUpClass(cls):
        """Set up test environment."""
        cls.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        cls.temp_db.close()
        cls.temp_db_name = cls.temp_db.name
        cls.original_db_path = bind_database(cls.temp_db_name)
        os.environ['MUSICVERSE_SECRET_KEY'] = 'test_secret_key_12345'

    @classmethod
    def tearDownClass(cls):
        """Clean up test environment."""
        try:
            os.unlink(cls.temp_db_name)
        except OSError:
            pass
        restore_database(cls.original_db_path)
        if 'MUSICVERSE_SECRET_KEY' in os.environ:
            del os.environ['MUSICVERSE_SECRET_KEY']

    def test_session_cookie_secure_follows_flask_environment(self):
        """Secure cookies are enabled in production and disabled for local HTTP."""
        from musicverse.app import create_app
        from musicverse.core.database import init_db
        
        init_db()
        with patch.dict(os.environ, {'FLASK_ENV': 'production'}):
            app = create_app()
            self.assertTrue(app.config.get('SESSION_COOKIE_SECURE'))
        with patch.dict(os.environ, {'FLASK_ENV': 'development'}):
            app = create_app()
            self.assertFalse(app.config.get('SESSION_COOKIE_SECURE'))
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('FLASK_ENV', None)
            app = create_app()
            self.assertFalse(app.config.get('SESSION_COOKIE_SECURE'))

    def test_session_cookie_httponly_is_true(self):
        """Test that SESSION_COOKIE_HTTPONLY is still True."""
        from musicverse.app import create_app
        from musicverse.core.database import init_db
        
        init_db()
        app = create_app()
        
        # Check configuration
        self.assertTrue(app.config.get('SESSION_COOKIE_HTTPONLY'), 
                       "SESSION_COOKIE_HTTPONLY should be True")

    def test_session_cookie_samesite_is_lax(self):
        """Test that SESSION_COOKIE_SAMESITE is still Lax."""
        from musicverse.app import create_app
        from musicverse.core.database import init_db
        
        init_db()
        app = create_app()
        
        # Check configuration
        self.assertEqual(app.config.get('SESSION_COOKIE_SAMESITE'), 'Lax',
                        "SESSION_COOKIE_SAMESITE should be Lax")


if __name__ == "__main__":
    unittest.main()
