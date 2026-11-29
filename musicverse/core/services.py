"""Business logic layer for MusicVerse.

Provides high-level functions for the MVP features.
All functions use repository.py for data access.
"""
from typing import List, Optional
from .models import Song, Playlist
from .repository import (
    get_all_songs as repo_get_all_songs,
    get_song_by_id,
    search_songs as repo_search_songs,
    get_favorite_songs,
    toggle_favorite as repo_toggle_favorite,
    create_playlist,
    get_playlist_by_id,
    get_playlist_songs,
    get_all_playlists,
    get_unique_moods,
    add_song_to_playlist,
    update_song_ecoutes,
    get_songs_by_mood,
    get_stats,
    create_song as repo_create_song,
    update_song as repo_update_song,
    delete_song as repo_delete_song,
    set_song_audio_file as repo_set_song_audio_file,
    set_song_cover_file as repo_set_song_cover_file,
    set_song_lyrics as repo_set_song_lyrics,
)


def search_songs(query: str, limit: Optional[int] = None) -> List[Song]:
    """Search songs by titre, artiste, album, genre, or humeur.
    
    Args:
        query: Search term (partial match).
        limit: Maximum number of results to return.
    
    Returns:
        List of matching Song objects.
    """
    return repo_search_songs(query, limit)


def get_all_songs_service() -> List[Song]:
    """Get all songs from the library."""
    return repo_get_all_songs()


def get_favorites() -> List[Song]:
    """Get all songs marked as favorites."""
    return get_favorite_songs()


def set_favorite(song_id: int, is_favorite: bool) -> bool:
    """Set or unset a song as favorite.
    
    Args:
        song_id: ID of the song to update.
        is_favorite: True to mark as favorite, False to unmark.
    
    Returns:
        The new favorite status.
    
    Raises:
        ValueError: If song_id does not exist.
    """
    current_song = get_song_by_id(song_id)
    if current_song is None:
        raise ValueError(f"Song with ID {song_id} not found")
    
    if current_song.is_favorite != is_favorite:
        repo_toggle_favorite(song_id)
    return is_favorite


def toggle_favorite(song_id: int) -> bool:
    """Toggle the favorite status of a song.
    
    Args:
        song_id: ID of the song to toggle.
    
    Returns:
        The new favorite status.
    
    Raises:
        ValueError: If song_id does not exist.
    """
    return repo_toggle_favorite(song_id)


def create_playlist_by_mood(name: str, mood: str) -> Playlist:
    """Create a playlist containing all songs with the specified mood.
    
    Args:
        name: Name of the new playlist.
        mood: Mood to filter songs by.
    
    Returns:
        The created Playlist object.
    """
    playlist = create_playlist(name)
    songs = get_songs_by_mood(mood)
    
    for position, song in enumerate(songs):
        add_song_to_playlist(playlist.id, song.id, position)
    
    return playlist


def find_similar_songs(song_id: int, limit: int = 3) -> List[Song]:
    """Find songs similar to the specified song.
    
    Similarity is based on matching genre OR mood.
    The source song is excluded from results.
    
    Args:
        song_id: ID of the source song.
        limit: Maximum number of similar songs to return.
    
    Returns:
        List of similar Song objects (up to limit).
    
    Raises:
        ValueError: If song_id does not exist.
    """
    source_song = get_song_by_id(song_id)
    if source_song is None:
        raise ValueError(f"Song with ID {song_id} not found")
    
    all_songs = repo_get_all_songs()
    similar_songs = []
    
    for song in all_songs:
        if song.id == song_id:
            continue  # Skip the source song itself
        if song.genre == source_song.genre or song.humeur == source_song.humeur:
            similar_songs.append(song)
    
    # Sort by écoutes (descending) to get most popular similar songs first
    similar_songs.sort(key=lambda s: s.ecoutes, reverse=True)
    
    return similar_songs[:limit]


def simulate_listens(song_id: int, count: int = 1) -> None:
    """Simulate listening to a song by incrementing its écoutes counter.
    
    Args:
        song_id: ID of the song.
        count: Number of écoutes to add (default: 1).
    
    Raises:
        ValueError: If song_id does not exist.
    """
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    update_song_ecoutes(song_id, count)


def get_all_playlists_service() -> List[Playlist]:
    """Get all playlists."""
    return get_all_playlists()


def get_unique_moods_service() -> List[str]:
    """Get all unique moods from songs."""
    return get_unique_moods()


def get_statistics() -> dict:
    """Get library statistics.
    
    Returns:
        Dictionary with:
        - top_artistes: List of top 3 artistes by total écoutes (SUM)
        - top_genres: List of top 3 genres by total écoutes (SUM)
        - most_listened: Most listened song (titre, artiste, écoutes)
    """
    return get_stats()


def attach_song_audio(song_id: int, audio_file: str) -> None:
    """Attach a stored audio filename to an existing song."""
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    repo_set_song_audio_file(song_id, audio_file)


def attach_song_cover(song_id: int, cover_file: str) -> None:
    """Attach a locally stored cover image to an existing song."""
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    repo_set_song_cover_file(song_id, cover_file)


def save_song_lyrics(song_id: int, lyrics: str) -> None:
    """Save user-provided lyrics for an existing song."""
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    if len(lyrics) > 20000:
        raise ValueError("Les paroles ne peuvent pas dépasser 20 000 caractères.")
    repo_set_song_lyrics(song_id, lyrics)


def create_song(titre: str, artiste: str, album: str, duree: int, annee: int, genre: str, humeur: str) -> Song:
    """Create a new song with validation.
    
    Args:
        titre: Song title (required, non-empty)
        artiste: Artist name (required, non-empty)
        album: Album name (optional)
        duree: Duration in seconds (required, positive integer)
        annee: Year (required, positive integer)
        genre: Genre (required, non-empty)
        humeur: Mood (required, non-empty)
    
    Returns:
        The created Song object with auto-generated ID.
    
    Raises:
        ValueError: If required fields are missing or invalid.
    """
    # Validate required fields
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    if not artiste or not artiste.strip():
        raise ValueError("L'artiste est obligatoire")
    if not genre or not genre.strip():
        raise ValueError("Le genre est obligatoire")
    if not humeur or not humeur.strip():
        raise ValueError("L'humeur est obligatoire")
    
    # Validate numbers
    if not isinstance(duree, int) or duree <= 0:
        raise ValueError("La durée doit être un nombre entier positif")
    if not isinstance(annee, int) or annee <= 0:
        raise ValueError("L'année doit être un nombre entier positif")
    
    # Create the song
    return repo_create_song(titre, artiste, album, duree, annee, genre, humeur)


def update_song(song_id: int, titre: str, artiste: str, album: str, duree: int, annee: int, genre: str, humeur: str) -> Song:
    """Update an existing song with validation.
    
    Args:
        song_id: ID of the song to update.
        titre: Song title (required, non-empty)
        artiste: Artist name (required, non-empty)
        album: Album name (optional)
        duree: Duration in seconds (required, positive integer)
        annee: Year (required, positive integer)
        genre: Genre (required, non-empty)
        humeur: Mood (required, non-empty)
    
    Returns:
        The updated Song object.
    
    Raises:
        ValueError: If required fields are missing or invalid, or if song does not exist.
    """
    # Validate song exists
    existing_song = get_song_by_id(song_id)
    if existing_song is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    
    # Validate required fields
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    if not artiste or not artiste.strip():
        raise ValueError("L'artiste est obligatoire")
    if not genre or not genre.strip():
        raise ValueError("Le genre est obligatoire")
    if not humeur or not humeur.strip():
        raise ValueError("L'humeur est obligatoire")
    
    # Validate numbers
    if not isinstance(duree, int) or duree <= 0:
        raise ValueError("La durée doit être un nombre entier positif")
    if not isinstance(annee, int) or annee <= 0:
        raise ValueError("L'année doit être un nombre entier positif")
    
    # Update the song
    updated_song = repo_update_song(song_id, titre, artiste, album, duree, annee, genre, humeur)
    if updated_song is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    return updated_song


def delete_song(song_id: int) -> None:
    """Delete a song from the database.
    
    Args:
        song_id: ID of the song to delete.
    
    Raises:
        ValueError: If song does not exist.
    """
    # Validate song exists
    if get_song_by_id(song_id) is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    
    # Delete the song (cascade will remove from playlist_songs)
    if not repo_delete_song(song_id):
        raise ValueError(f"Impossible de supprimer la chanson avec l'ID {song_id}")
