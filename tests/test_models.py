"""Tests for data models."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from musicverse.core.models import Song, Playlist, PlaylistSong, User, UserFavorite


class TestSongModel(unittest.TestCase):
    """Test Song dataclass model."""
    
    def test_song_creation(self):
        """Test creating a Song with all fields."""
        song = Song(
            id=1,
            titre="Test Title",
            artiste="Test Artist",
            album="Test Album",
            genre="Rock",
            is_favorite=True,
            audio_file="test.mp3",
            cover_file="cover.jpg",
            created_by=1
        )
        
        self.assertEqual(song.id, 1)
        self.assertEqual(song.titre, "Test Title")
        self.assertEqual(song.artiste, "Test Artist")
        self.assertEqual(song.album, "Test Album")
        self.assertEqual(song.genre, "Rock")
        self.assertTrue(song.is_favorite)
        self.assertEqual(song.audio_file, "test.mp3")
        self.assertEqual(song.cover_file, "cover.jpg")
        self.assertEqual(song.created_by, 1)
    
    def test_song_creation_minimal(self):
        """Test creating a Song with minimal fields (defaults)."""
        song = Song(
            id=1,
            titre="Test Title",
            artiste="Test Artist",
            album="Test Album"
        )
        
        self.assertEqual(song.id, 1)
        self.assertEqual(song.titre, "Test Title")
        self.assertEqual(song.artiste, "Test Artist")
        self.assertEqual(song.album, "Test Album")
        self.assertEqual(song.genre, "")  # Default value
        self.assertFalse(song.is_favorite)  # Default value
        self.assertIsNone(song.audio_file)  # Default value
        self.assertIsNone(song.cover_file)  # Default value
        self.assertIsNone(song.created_by)  # Default value
    
    def test_song_equality(self):
        """Test Song equality comparison."""
        song1 = Song(id=1, titre="Title", artiste="Artist", album="Album")
        song2 = Song(id=1, titre="Title", artiste="Artist", album="Album")
        song3 = Song(id=2, titre="Title", artiste="Artist", album="Album")
        
        self.assertEqual(song1, song2)
        self.assertNotEqual(song1, song3)


class TestPlaylistModel(unittest.TestCase):
    """Test Playlist dataclass model."""
    
    def test_playlist_creation(self):
        """Test creating a Playlist."""
        playlist = Playlist(id=1, nom="Test Playlist")
        
        self.assertEqual(playlist.id, 1)
        self.assertEqual(playlist.nom, "Test Playlist")
    
    def test_playlist_equality(self):
        """Test Playlist equality comparison."""
        playlist1 = Playlist(id=1, nom="Test")
        playlist2 = Playlist(id=1, nom="Test")
        playlist3 = Playlist(id=2, nom="Test")
        
        self.assertEqual(playlist1, playlist2)
        self.assertNotEqual(playlist1, playlist3)


class TestPlaylistSongModel(unittest.TestCase):
    """Test PlaylistSong dataclass model."""
    
    def test_playlist_song_creation(self):
        """Test creating a PlaylistSong."""
        playlist_song = PlaylistSong(
            playlist_id=1,
            song_id=10,
            position=5
        )
        
        self.assertEqual(playlist_song.playlist_id, 1)
        self.assertEqual(playlist_song.song_id, 10)
        self.assertEqual(playlist_song.position, 5)
    
    def test_playlist_song_creation_default_position(self):
        """Test creating a PlaylistSong with default position."""
        playlist_song = PlaylistSong(playlist_id=1, song_id=10)
        
        self.assertEqual(playlist_song.playlist_id, 1)
        self.assertEqual(playlist_song.song_id, 10)
        self.assertEqual(playlist_song.position, 0)  # Default value


class TestUserModel(unittest.TestCase):
    """Test User dataclass model."""
    
    def test_user_creation(self):
        """Test creating a User with all fields."""
        user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password_hash="hashed_password",
            is_admin=True,
            created_at="2024-01-01 00:00:00"
        )
        
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.password_hash, "hashed_password")
        self.assertTrue(user.is_admin)
        self.assertEqual(user.created_at, "2024-01-01 00:00:00")
    
    def test_user_creation_minimal(self):
        """Test creating a User with minimal fields (defaults)."""
        user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password_hash="hashed_password"
        )
        
        self.assertEqual(user.id, 1)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.password_hash, "hashed_password")
        self.assertFalse(user.is_admin)  # Default value
        self.assertIsNone(user.created_at)  # Default value


class TestUserFavoriteModel(unittest.TestCase):
    """Test UserFavorite dataclass model."""
    
    def test_user_favorite_creation(self):
        """Test creating a UserFavorite."""
        favorite = UserFavorite(
            user_id=1,
            song_id=10,
            created_at="2024-01-01 00:00:00"
        )
        
        self.assertEqual(favorite.user_id, 1)
        self.assertEqual(favorite.song_id, 10)
        self.assertEqual(favorite.created_at, "2024-01-01 00:00:00")
    
    def test_user_favorite_creation_default(self):
        """Test creating a UserFavorite with default created_at."""
        favorite = UserFavorite(user_id=1, song_id=10)
        
        self.assertEqual(favorite.user_id, 1)
        self.assertEqual(favorite.song_id, 10)
        self.assertIsNone(favorite.created_at)  # Default value


if __name__ == "__main__":
    unittest.main()
