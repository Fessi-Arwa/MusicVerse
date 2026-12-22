"""Repository layer for MusicVerse.

Provides CRUD operations for the database.
All functions use database.py for connections.
"""
from typing import List, Optional
from .database import get_db_connection, exec_sql
from .models import Song, Playlist, PlaylistSong, User, UserFavorite


def get_all_songs() -> List[Song]:
    """Get all songs from the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM songs")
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
                created_by=row["created_by"],
            )
            for row in rows
        ]


def get_song_by_id(song_id: int) -> Optional[Song]:
    """Get a song by its ID. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM songs WHERE id = ?", (song_id,))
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
                created_by=row["created_by"],
            )
        return None


def search_songs(query: str, limit: Optional[int] = None) -> List[Song]:
    """Search songs by title, artist, album, or genre (partial match)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        search_pattern = f"%{query}%"
        exec_sql(cursor, """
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
                created_by=row["created_by"],
            )
            for row in rows
        ]
        if limit:
            return songs[:limit]
        return songs


def get_favorite_songs() -> List[Song]:
    """Get all songs marked as favorites (global is_favorite flag preserved for backward compatibility)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Use parameter for compatibility with both SQLite and PostgreSQL
        exec_sql(cursor, "SELECT * FROM songs WHERE is_favorite = ?", (True,))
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
                created_by=row["created_by"],
            )
            for row in rows
        ]


def toggle_favorite(song_id: int) -> bool:
    """Toggle the favorite status of a song. Returns the new status."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT is_favorite FROM songs WHERE id = ?", (song_id,))
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Song with ID {song_id} not found")
        
        new_status = not bool(row["is_favorite"])
        exec_sql(cursor, 
            "UPDATE songs SET is_favorite = ? WHERE id = ?",
            (int(new_status), song_id)
        )
        conn.commit()
        return new_status


def create_playlist(name: str) -> Playlist:
    """Create a new playlist. Returns the created Playlist."""
    from .database import insert_and_get_id
    with get_db_connection() as conn:
        cursor = conn.cursor()
        playlist_id = insert_and_get_id(
            cursor, "playlists", "nom", "?", (name,)
        )
        conn.commit()
        return Playlist(id=playlist_id, nom=name)


def get_all_playlists() -> List[Playlist]:
    """Get all playlists from the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM playlists ORDER BY nom")
        rows = cursor.fetchall()
        return [
            Playlist(id=row["id"], nom=row["nom"])
            for row in rows
        ]


def get_playlist_by_id(playlist_id: int) -> Optional[Playlist]:
    """Get a playlist by its ID. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM playlists WHERE id = ?", (playlist_id,))
        row = cursor.fetchone()
        if row:
            return Playlist(id=row["id"], nom=row["nom"])
        return None


def get_playlist_songs(playlist_id: int) -> List[Song]:
    """Get all songs in a playlist, ordered by position."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, """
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
                created_by=row["created_by"],
            )
            for row in rows
        ]


def add_song_to_playlist(playlist_id: int, song_id: int, position: int = 0) -> None:
    """Add a song to a playlist at the specified position."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Check if song already exists in playlist
        exec_sql(cursor, 
            "SELECT * FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
            (playlist_id, song_id)
        )
        if cursor.fetchone():
            # Update position if song already exists
            exec_sql(cursor, 
                "UPDATE playlist_songs SET position = ? WHERE playlist_id = ? AND song_id = ?",
                (position, playlist_id, song_id)
            )
        else:
            # Insert new entry
            exec_sql(cursor, 
                "INSERT INTO playlist_songs (playlist_id, song_id, position) VALUES (?, ?, ?)",
                (playlist_id, song_id, position)
            )
        conn.commit()


def remove_song_from_playlist(playlist_id: int, song_id: int) -> None:
    """Remove a song from a playlist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "DELETE FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
            (playlist_id, song_id)
        )
        conn.commit()


def delete_playlist(playlist_id: int) -> None:
    """Delete a playlist (and its songs via CASCADE)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "DELETE FROM playlists WHERE id = ?", (playlist_id,))
        conn.commit()


def update_playlist(playlist_id: int, new_name: str) -> Optional[Playlist]:
    """Update a playlist's name. Returns the updated Playlist or None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "UPDATE playlists SET nom = ? WHERE id = ?", (new_name, playlist_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            return None
        
        exec_sql(cursor, "SELECT * FROM playlists WHERE id = ?", (playlist_id,))
        row = cursor.fetchone()
        if row:
            return Playlist(id=row["id"], nom=row["nom"])
        return None


def set_song_audio_file(song_id: int, audio_file: str) -> None:
    """Associate a locally uploaded audio file with a song."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "UPDATE songs SET audio_file = ? WHERE id = ?", (audio_file, song_id))
        if cursor.rowcount == 0:
            raise ValueError(f"Song with ID {song_id} not found")
        conn.commit()


def set_song_cover_file(song_id: int, cover_file: str) -> None:
    """Associate a locally uploaded cover image with a song."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "UPDATE songs SET cover_file = ? WHERE id = ?", (cover_file, song_id))
        if cursor.rowcount == 0:
            raise ValueError(f"Song with ID {song_id} not found")
        conn.commit()


def create_song(
    titre: str,
    artiste: str,
    album: Optional[str],
    genre: str,
    created_by: Optional[int] = None,
) -> Song:
    """Create a song with its title, artist, album, genre, and optional creator.
    
    The song is inserted with an auto-generated ID and no statistics.
    
    Args:
        titre: Song title (required)
        artiste: Artist name (required)
        album: Album name (optional)
        genre: Music genre (required)
        created_by: User ID who created the song (optional, for admin tracking)
    Returns:
        The created Song object with its auto-generated ID.
    """
    from .database import insert_and_get_id
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if created_by is not None:
            song_id = insert_and_get_id(
                cursor, "songs",
                "titre, artiste, album, genre, created_by",
                "?, ?, ?, ?, ?",
                (titre, artiste, album, genre, created_by)
            )
        else:
            song_id = insert_and_get_id(
                cursor, "songs",
                "titre, artiste, album, genre",
                "?, ?, ?, ?",
                (titre, artiste, album, genre)
            )
        conn.commit()
        
        # Return the song with all fields
        exec_sql(cursor, "SELECT * FROM songs WHERE id = ?", (song_id,))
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
            created_by=row["created_by"],
        )


def update_song(song_id: int, titre: str, artiste: str, album: Optional[str], genre: str) -> Optional[Song]:
    """Update a song's title, artist, album, and genre."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, """
            UPDATE songs 
            SET titre = ?, artiste = ?, album = ?, genre = ?
            WHERE id = ?
        """, (titre, artiste, album, genre, song_id))
        conn.commit()
        
        if cursor.rowcount == 0:
            return None
        
        # Return the updated song
        exec_sql(cursor, "SELECT * FROM songs WHERE id = ?", (song_id,))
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
                created_by=row["created_by"],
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
        exec_sql(cursor, "DELETE FROM songs WHERE id = ?", (song_id,))
        conn.commit()
        return cursor.rowcount > 0


# ============================================================================
# USER REPOSITORY FUNCTIONS
# ============================================================================

def create_user(
    username: str,
    email: str,
    password_hash: str,
    is_admin: bool = False
) -> User:
    """Create a new user.
    
    Args:
        username: Unique username
        email: Unique email
        password_hash: Hashed password (bcrypt, scrypt, etc.)
        is_admin: Whether the user has admin privileges
    
    Returns:
        The created User object
    """
    from .database import insert_and_get_id
    with get_db_connection() as conn:
        cursor = conn.cursor()
        user_id = insert_and_get_id(
            cursor, "users",
            "username, email, password_hash, is_admin",
            "?, ?, ?, ?",
            (username, email, password_hash, int(is_admin))
        )
        conn.commit()
        
        exec_sql(cursor, "SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return User(
            id=row["id"],
            username=row["username"],
            email=row["email"],
            password_hash=row["password_hash"],
            is_admin=bool(row["is_admin"]),
            created_at=row["created_at"],
        )


def get_user_by_id(user_id: int) -> Optional[User]:
    """Get a user by ID. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row:
            return User(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                is_admin=bool(row["is_admin"]),
                created_at=row["created_at"],
            )
        return None


def get_user_by_username(username: str) -> Optional[User]:
    """Get a user by username. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        if row:
            return User(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                is_admin=bool(row["is_admin"]),
                created_at=row["created_at"],
            )
        return None


def get_user_by_email(email: str) -> Optional[User]:
    """Get a user by email. Returns None if not found."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        if row:
            return User(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                is_admin=bool(row["is_admin"]),
                created_at=row["created_at"],
            )
        return None


def get_all_users() -> List[User]:
    """Get all users from the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT * FROM users ORDER BY username")
        rows = cursor.fetchall()
        return [
            User(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                is_admin=bool(row["is_admin"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]


def update_user_password(user_id: int, new_password_hash: str) -> bool:
    """Update a user's password hash.
    
    Returns:
        True if the user was found and updated, False otherwise.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_password_hash, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0


def update_user_admin_status(user_id: int, is_admin: bool) -> bool:
    """Update a user's admin status.
    
    Returns:
        True if the user was found and updated, False otherwise.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "UPDATE users SET is_admin = ? WHERE id = ?",
            (int(is_admin), user_id)
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_user(user_id: int) -> bool:
    """Delete a user from the database.
    
    Note: This will cascade delete user_favorites due to ON DELETE CASCADE.
    
    Returns:
        True if the user was deleted, False otherwise.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Note: Songs created by this user will NOT be deleted (created_by is just a reference)
        exec_sql(cursor, "DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount > 0


# ============================================================================
# USER FAVORITES REPOSITORY FUNCTIONS
# ============================================================================

def add_user_favorite(user_id: int, song_id: int) -> None:
    """Add a song to a user's favorites."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # INSERT OR IGNORE is SQLite-specific; use ON CONFLICT for PostgreSQL
        from .database import DB_ENGINE
        if DB_ENGINE == "sqlite":
            exec_sql(cursor, 
                """INSERT OR IGNORE INTO user_favorites (user_id, song_id)
                   VALUES (?, ?)""",
                (user_id, song_id)
            )
        else:
            exec_sql(cursor, 
                """INSERT INTO user_favorites (user_id, song_id)
                   VALUES (?, ?) ON CONFLICT DO NOTHING""",
                (user_id, song_id)
            )
        conn.commit()


def remove_user_favorite(user_id: int, song_id: int) -> None:
    """Remove a song from a user's favorites."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "DELETE FROM user_favorites WHERE user_id = ? AND song_id = ?",
            (user_id, song_id)
        )
        conn.commit()


def check_user_favorite(user_id: int, song_id: int) -> bool:
    """Check if a song is in a user's favorites.
    
    Returns:
        True if the song is favorited by the user, False otherwise.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "SELECT 1 FROM user_favorites WHERE user_id = ? AND song_id = ?",
            (user_id, song_id)
        )
        return cursor.fetchone() is not None


def get_user_favorites(user_id: int) -> List[Song]:
    """Get all songs that a user has favorited."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, """
            SELECT s.* FROM songs s
            JOIN user_favorites uf ON s.id = uf.song_id
            WHERE uf.user_id = ?
            ORDER BY uf.created_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        return [
            Song(
                id=row["id"],
                titre=row["titre"],
                artiste=row["artiste"],
                album=row["album"],
                genre=row["genre"] or "",
                is_favorite=True,  # Always True for user favorites
                audio_file=row["audio_file"],
                cover_file=row["cover_file"],
                created_by=row["created_by"],
            )
            for row in rows
        ]


def get_user_favorites_count(user_id: int) -> int:
    """Get the number of favorites for a user."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, 
            "SELECT COUNT(*) FROM user_favorites WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        return row["COUNT(*)"] if row else 0

