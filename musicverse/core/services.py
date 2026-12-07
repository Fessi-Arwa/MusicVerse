"""Business logic for the MusicVerse library and playlists."""
from typing import List, Optional

from .models import Playlist, Song
from .repository import (
    add_song_to_playlist,
    create_playlist,
    create_song as repo_create_song,
    delete_playlist,
    delete_song as repo_delete_song,
    get_all_playlists,
    get_all_songs as repo_get_all_songs,
    get_favorite_songs,
    get_playlist_by_id,
    get_playlist_songs,
    get_song_by_id,
    remove_song_from_playlist,
    search_songs as repo_search_songs,
    set_song_audio_file as repo_set_song_audio_file,
    set_song_cover_file as repo_set_song_cover_file,
    toggle_favorite as repo_toggle_favorite,
    update_playlist,
    update_song as repo_update_song,
)


def search_songs(query: str, limit: Optional[int] = None) -> List[Song]:
    """Search the title, artist, album, and genre fields."""
    return repo_search_songs(query, limit)


def get_all_songs_service() -> List[Song]:
    return repo_get_all_songs()


def get_favorites() -> List[Song]:
    return get_favorite_songs()


def set_favorite(song_id: int, is_favorite: bool) -> bool:
    song = get_song_by_id(song_id)
    if song is None:
        raise ValueError(f"Song with ID {song_id} not found")
    if song.is_favorite != is_favorite:
        repo_toggle_favorite(song_id)
    return is_favorite


def toggle_favorite(song_id: int) -> bool:
    return repo_toggle_favorite(song_id)


def get_all_playlists_service() -> List[Playlist]:
    return get_all_playlists()


def create_playlist_service(name: str) -> Playlist:
    name = name.strip()
    if not name:
        raise ValueError("Le nom de la playlist est obligatoire")
    return create_playlist(name)


def add_song_to_playlist_service(playlist_id: int, song_id: int) -> None:
    if get_playlist_by_id(playlist_id) is None:
        raise ValueError("Cette playlist n'existe pas")
    if get_song_by_id(song_id) is None:
        raise ValueError("Cette chanson n'existe pas")
    position = len(get_playlist_songs(playlist_id))
    add_song_to_playlist(playlist_id, song_id, position)


def remove_song_from_playlist_service(playlist_id: int, song_id: int) -> None:
    remove_song_from_playlist(playlist_id, song_id)


def delete_playlist_service(playlist_id: int) -> None:
    if get_playlist_by_id(playlist_id) is None:
        raise ValueError(f"La playlist avec l'ID {playlist_id} n'existe pas")
    delete_playlist(playlist_id)


def update_playlist_service(playlist_id: int, new_name: str) -> Playlist:
    if not new_name or not new_name.strip():
        raise ValueError("Le nom de la playlist est obligatoire")
    playlist = update_playlist(playlist_id, new_name.strip())
    if playlist is None:
        raise ValueError(f"La playlist avec l'ID {playlist_id} n'existe pas")
    return playlist


def find_similar_songs(song_id: int, limit: int = 3) -> List[Song]:
    """Find other songs by the same artist, album, or genre."""
    source = get_song_by_id(song_id)
    if source is None:
        raise ValueError(f"Song with ID {song_id} not found")
    matches = [
        song for song in repo_get_all_songs()
        if song.id != song_id and (
            song.artiste.casefold() == source.artiste.casefold()
            or (source.album and song.album and song.album.casefold() == source.album.casefold())
            or (source.genre and song.genre and song.genre.casefold() == source.genre.casefold())
        )
    ]
    return matches[:max(0, limit)]


def attach_song_audio(song_id: int, audio_file: str) -> None:
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    repo_set_song_audio_file(song_id, audio_file)


def attach_song_cover(song_id: int, cover_file: str) -> None:
    if get_song_by_id(song_id) is None:
        raise ValueError(f"Song with ID {song_id} not found")
    repo_set_song_cover_file(song_id, cover_file)


def create_song(
    titre: str,
    artiste: str,
    album: Optional[str] = None,
    genre: str = "",
    created_by: Optional[int] = None,
) -> Song:
    """Create a song with title, artist, optional album, and genre."""
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    if not artiste or not artiste.strip():
        raise ValueError("L'artiste est obligatoire")
    if not genre or not genre.strip():
        raise ValueError("Le genre musical est obligatoire")
    return repo_create_song(
        titre.strip(), artiste.strip(), album.strip() if album else None,
        genre.strip(), created_by=created_by,
    )


def update_song(song_id: int, titre: str, artiste: str, album: Optional[str], genre: str) -> Song:
    if get_song_by_id(song_id) is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    if not titre or not titre.strip():
        raise ValueError("Le titre est obligatoire")
    if not artiste or not artiste.strip():
        raise ValueError("L'artiste est obligatoire")
    if not genre or not genre.strip():
        raise ValueError("Le genre musical est obligatoire")
    song = repo_update_song(
        song_id, titre.strip(), artiste.strip(), album.strip() if album else None, genre.strip()
    )
    if song is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    return song


def delete_song(song_id: int) -> None:
    if get_song_by_id(song_id) is None:
        raise ValueError(f"La chanson avec l'ID {song_id} n'existe pas")
    if not repo_delete_song(song_id):
        raise ValueError(f"Impossible de supprimer la chanson avec l'ID {song_id}")
