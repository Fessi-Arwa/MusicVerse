"""Repository layer for MusicVerse.

Provides CRUD operations for the database.
All functions use database.py for connections.
"""
from typing import List, Optional
from .database import get_db_connection
from .models import Song, Playlist, PlaylistSong


def get_all_songs() -> List[Song]:
    """Get all songs from the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM songs")
        rows = cursor.fetchall()
        return [
            Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=bool(row["is_favorite"]),
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
            for row in rows
        ]


def get_song_by_id(song_id: int) -> Optional[Song]:
    """Get a song by its ID. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM songs WHERE id = ?", (song_id,))
        row = cursor.fetchone()
        if row:
            return Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=bool(row["is_favorite"]),
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
        return None


def search_songs(query: str, limit: Optional[int] = None) -> List[Song]:
    """Search songs by title, artist, album, or genre (partial match)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        search_pattern = f"%{query}%"
        cursor.execute("""
            SELECT * FROM songs
            WHERE titre LIKE ? OR artiste LIKE ? OR album LIKE ? OR genre LIKE ?
        """, (search_pattern, search_pattern, search_pattern, search_pattern))
        rows = cursor.fetchall()
        songs = [
            Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=bool(row["is_favorite"]),
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
            for row in rows
        ]
        if limit:
            return songs[:limit]
        return songs


def get_favorite_songs() -> List[Song]:
    """Get all songs marked as favorites."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM songs WHERE is_favorite = 1")
        rows = cursor.fetchall()
        return [
            Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=True,
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
            for row in rows
        ]


def toggle_favorite(song_id: int) -> bool:
    """Toggle the favorite status of a song. Returns the new status."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_favorite FROM songs WHERE id = ?", (song_id,))
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Song with ID {song_id} not found")
        
        new_status = not bool(row["is_favorite"])
        cursor.execute(
            "UPDATE songs SET is_favorite = ? WHERE id = ?",
            (int(new_status), song_id)
        )
        conn.commit()
        return new_status


def create_playlist(name: str) -> Playlist:
    """Create a new playlist. Returns the created Playlist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO playlists (nom) VALUES (?)", (name,))
        playlist_id = cursor.lastrowid
        conn.commit()
        return Playlist(id=playlist_id, nom=name)


def get_all_playlists() -> List[Playlist]:
    """Get all playlists from the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM playlists ORDER BY nom")
        rows = cursor.fetchall()
        return [
            Playlist(id=row["id"], nom=row["nom"])
            for row in rows
        ]


def get_playlist_by_id(playlist_id: int) -> Optional[Playlist]:
    """Get a playlist by its ID. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,))
        row = cursor.fetchone()
        if row:
            return Playlist(id=row["id"], nom=row["nom"])
        return None


def get_playlist_songs(playlist_id: int) -> List[Song]:
    """Get all songs in a playlist, ordered by position."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.* FROM songs s
            JOIN playlist_songs ps ON s.id = ps.song_id
            WHERE ps.playlist_id = ?
            ORDER BY ps.position
        """, (playlist_id,))
        rows = cursor.fetchall()
        return [
            Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=bool(row["is_favorite"]),
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
            for row in rows
        ]


def add_song_to_playlist(playlist_id: int, song_id: int, position: int = 0) -> None:
    """Add a song to a playlist at the specified position."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Check if song already exists in playlist
        cursor.execute(
            "SELECT * FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
            (playlist_id, song_id)
        )
        if cursor.fetchone():
            # Update position if song already exists
            cursor.execute(
                "UPDATE playlist_songs SET position = ? WHERE playlist_id = ? AND song_id = ?",
                (position, playlist_id, song_id)
            )
        else:
            # Insert new entry
            cursor.execute(
                "INSERT INTO playlist_songs (playlist_id, song_id, position) VALUES (?, ?, ?)",
                (playlist_id, song_id, position)
            )
        conn.commit()


def remove_song_from_playlist(playlist_id: int, song_id: int) -> None:
    """Remove a song from a playlist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
            (playlist_id, song_id)
        )
        conn.commit()


def delete_playlist(playlist_id: int) -> None:
    """Delete a playlist (and its songs via CASCADE)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
        conn.commit()


def update_playlist(playlist_id: int, new_name: str) -> Optional[Playlist]:
    """Update a playlist's name. Returns the updated Playlist or None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE playlists SET nom = ? WHERE id = ?", (new_name, playlist_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            return None
        
        cursor.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,))
        row = cursor.fetchone()
        if row:
            return Playlist(id=row["id"], nom=row["nom"])
        return None


def set_song_audio_file(song_id: int, audio_file: str) -> None:
    """Associate a locally uploaded audio file with a song."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE songs SET audio_file = ? WHERE id = ?", (audio_file, song_id))
        if cursor.rowcount == 0:
            raise ValueError(f"Song with ID {song_id} not found")
        conn.commit()


def set_song_cover_file(song_id: int, cover_file: str) -> None:
    """Associate a locally uploaded cover image with a song."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE songs SET cover_file = ? WHERE id = ?", (cover_file, song_id))
        if cursor.rowcount == 0:
            raise ValueError(f"Song with ID {song_id} not found")
        conn.commit()


def create_song(
    titre: str,
    artiste: str,
    album: Optional[str],
    genre: str,
) -> Song:
    """Create a song with its title, artist, album, and genre.
    
    The song is inserted with an auto-generated ID and no statistics.
    
    Args:
        titre: Song title (required)
        artiste: Artist name (required)
        album: Album name (optional)
        genre: Music genre (required)
    Returns:
        The created Song object with its auto-generated ID.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO songs (titre, artiste, album, genre)
            VALUES (?, ?, ?, ?)
        """, (titre, artiste, album, genre))
        song_id = cursor.lastrowid
        conn.commit()
        
        # Return the song with all fields
        cursor.execute("SELECT * FROM songs WHERE id = ?", (song_id,))
        row = cursor.fetchone()
        return Song(
            id=row["id"],
            titre=row["titre"],
            artiste=row["artiste"],
            album=row["album"],
            genre=row["genre"] or "",
            is_favorite=bool(row["is_favorite"]),
            audio_file=row["audio_file"],
            cover_file=row["cover_file"],
        )


def update_song(song_id: int, titre: str, artiste: str, album: Optional[str], genre: str) -> Optional[Song]:
    """Update a song's title, artist, album, and genre."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE songs 
            SET titre = ?, artiste = ?, album = ?, genre = ?
            WHERE id = ?
        """, (titre, artiste, album, genre, song_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            return None
        
        # Return the updated song
        cursor.execute("SELECT * FROM songs WHERE id = ?", (song_id,))
        row = cursor.fetchone()
        if row:
            return Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=bool(row["is_favorite"]),
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
            )
        return None


def delete_song(song_id: int) -> bool:
    """Delete a song from the database.
    
    Args:
        song_id: ID of the song to delete.
    
    Returns:
        True if the song was deleted, False otherwise.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM songs WHERE id = ?", (song_id,))
        conn.commit()
        return cursor.rowcount > 0
