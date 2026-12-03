"""Data models for MusicVerse."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Song:
    """A library entry with only identifying and playback metadata."""
    id: int
    titre: str
    artiste: str
    album: str
    genre: str = ""
    is_favorite: bool = False
    audio_file: Optional[str] = None
    cover_file: Optional[str] = None
    created_by: Optional[int] = None


@dataclass
class Playlist:
    """Represents a playlist."""
    id: int
    nom: str


@dataclass
class PlaylistSong:
    """Represents a song in a playlist with its position."""
    playlist_id: int
    song_id: int
    position: int = 0


@dataclass
class User:
    """Represents a user in the multi-user system."""
    id: int
    username: str
    email: str
    password_hash: str
    is_admin: bool = False
    created_at: Optional[str] = None


@dataclass
class UserFavorite:
    """Represents a user's favorite song."""
    user_id: int
    song_id: int
    created_at: Optional[str] = None
