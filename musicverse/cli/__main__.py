"""JSON command-line interface for MusicVerse.

Supports both SQLite and PostgreSQL databases via DATABASE_URL.
"""
import argparse
import json
import sys

from musicverse.core.database import init_db
from musicverse.core.services import (
    create_playlist_service,
    find_similar_songs,
    get_all_songs_service,
    get_favorites,
    search_songs,
)


def song_to_dict(song) -> dict:
    return {
        "id": song.id,
        "titre": song.titre,
        "artiste": song.artiste,
        "album": song.album,
        "genre": song.genre,
        "is_favorite": song.is_favorite,
        "audio_file": song.audio_file,
        "cover_file": song.cover_file,
    }


def main():
    init_db()
    parser = argparse.ArgumentParser(description="MusicVerse CLI - Manage your music library")
    commands = parser.add_subparsers(dest="command")

    search = commands.add_parser("search", help="Search by title, artist, album, or genre")
    search.add_argument("--query", required=True)
    search.add_argument("--limit", type=int)

    playlist = commands.add_parser("create-playlist", help="Create an empty playlist")
    playlist.add_argument("--name", required=True)

    similar = commands.add_parser("similar", help="Find tracks by artist, album, or genre")
    similar.add_argument("--song-id", type=int, required=True)
    similar.add_argument("--limit", type=int, default=3)

    listing = commands.add_parser("list", help="List songs from the library")
    listing.add_argument("--favorites", action="store_true")

    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "search":
        result = [song_to_dict(song) for song in search_songs(args.query, args.limit)]
    elif args.command == "create-playlist":
        created = create_playlist_service(args.name)
        result = {"playlist_id": created.id, "nom": created.nom}
    elif args.command == "similar":
        result = [song_to_dict(song) for song in find_similar_songs(args.song_id, args.limit)]
    elif args.command == "list":
        songs = get_favorites() if args.favorites else get_all_songs_service()
        result = [song_to_dict(song) for song in songs]
    else:
        parser.error("Commande inconnue")

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
