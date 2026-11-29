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
    is_favorite: bool = False
    audio_file: Optional[str] = None
    cover_file: Optional[str] = None
    lyrics: str = ""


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
