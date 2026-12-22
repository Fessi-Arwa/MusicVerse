from pathlib import Path
import os
import secrets

from flask import Flask, render_template, url_for, redirect, request, abort, flash
from flask_login import LoginManager, UserMixin, current_user, login_required
from .routes import library_bp, playlists_bp, admin_required
from .routes_auth import auth_bp
from musicverse.core.database import init_db
from musicverse.core.services import get_all_songs_service
from musicverse.core.repository import get_all_users, get_user_by_id

# Flask-Login User class wrapper
class FlaskLoginUser(UserMixin):
    def __init__(self, user_data):
        self.id = user_data["id"]
        self.username = user_data["username"]
        self.is_admin = bool(user_data.get("is_admin", False))


def create_app():
    """Factory function to create and configure the Flask app."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024
    # Configure MUSICVERSE_SECRET_KEY for stable sessions across restarts.
    # A random process-local key keeps local development usable without storing
    # a reusable secret in the repository.
    app.config["SECRET_KEY"] = os.environ.get("MUSICVERSE_SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("FLASK_ENV", "").lower() == "production"

    # Initialize Flask-Login
    login_manager = LoginManager(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

    @login_manager.user_loader
    def load_user(user_id):
        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return None
        user = get_user_by_id(user_id)
        if user:
            return FlaskLoginUser({
                "id": user.id,
                "username": user.username,
                "is_admin": user.is_admin
            })
        return None

    # Initialize the database
    init_db()

    # Register blueprints
    app.register_blueprint(library_bp)
    app.register_blueprint(playlists_bp)
    app.register_blueprint(auth_bp)

    @app.route("/")
    @login_required
    def home():
        """Display the MusicVerse dashboard."""
        if current_user.is_admin:
            return redirect(url_for("admin_catalog"))

        all_songs = get_all_songs_service()
        # Select tracks from any admin account; account IDs are database-specific.
        admin_ids = {user.id for user in get_all_users() if user.is_admin}
        admin_songs = [song for song in all_songs if song.created_by in admin_ids]
        admin_songs.sort(key=lambda s: s.id, reverse=True)
        recent_admin_songs = admin_songs[:10]

        # Découverte des artistes - tous les artistes uniques avec leurs infos
        artists_data = {}
        for song in sorted(all_songs, key=lambda item: item.id, reverse=True):
            artist_name = song.artiste.strip()
            if not artist_name:
                continue
            artist_key = artist_name.casefold()
            if artist_key not in artists_data:
                artists_data[artist_key] = {
                    'name': artist_name,
                    'songs': [],
                    'song_count': 0,

                    'first_song_with_cover': None,
                }
            artists_data[artist_key]['songs'].append(song)
            artists_data[artist_key]['song_count'] += 1

            if song.cover_file and artists_data[artist_key]['first_song_with_cover'] is None:
                artists_data[artist_key]['first_song_with_cover'] = song

        artists = sorted(
            artists_data.values(),
            key=lambda artist: artist['songs'][0].id,
            reverse=True,
        )

        # Tous les genres uniques (en minuscule pour éviter les doublons)
        all_genres = set()
        for song in all_songs:
            if song.genre:
                all_genres.add(song.genre.strip().lower())
        genres = sorted(list(all_genres))

        # Chansons groupées par genre
        songs_by_genre = {}
        for genre in genres:
            genre_songs = [song for song in all_songs if song.genre and song.genre.strip().lower() == genre]
            genre_songs.sort(key=lambda s: s.id, reverse=True)
            songs_by_genre[genre] = genre_songs

        hero_image = Path(__file__).parent / "static" / "images" / "hero-girl-headphones.png"

        return render_template(
            "dashboard.html",
            recent_admin_songs=recent_admin_songs,
            artists=artists,
            genres=genres,
            songs_by_genre=songs_by_genre,
            hero_image_available=hero_image.is_file(),
        )



    @app.route("/artistes/<path:artist_name>")
    @login_required
    def artist_detail(artist_name):
        """Display all songs by a specific artist."""
        all_songs = get_all_songs_service()

        # Trouver les chansons de cet artiste (comparaison insensible à la casse)
        normalized_artist_name = artist_name.strip().casefold()
        artist_songs = [
            song for song in all_songs
            if song.artiste.strip().casefold() == normalized_artist_name
        ]

        if not artist_songs:
            # Rediriger vers la page d'accueil si l'artiste n'existe pas
            flash("L'artiste demandé n'existe pas.", "error")
            return redirect(url_for('home'))

        # Trouver une pochette pour cet artiste (n'importe laquelle)
        artist_cover_song = next((song for song in artist_songs if song.cover_file), None)

        # Trier les chansons par ID décroissant (plus récentes en premier)
        artist_songs.sort(key=lambda s: s.id, reverse=True)

        return render_template(
            "artist_detail.html",
            artist_name=artist_songs[0].artiste,
            songs=artist_songs,
            cover_song=artist_cover_song,
        )



    @app.route("/admin/catalog")
    @login_required
    @admin_required
    def admin_catalog():
        """Display the admin catalog management page."""
        from musicverse.core.services import get_all_songs_service, search_songs

        all_songs = get_all_songs_service()
        query = request.args.get('q', '')
        filter_genre = request.args.get('filter_genre', '')
        filter_artist = request.args.get('filter_artist', '')

        # Filtrer les chansons
        songs = all_songs
        if query:
            songs = search_songs(query)
        if filter_genre:
            songs = [song for song in songs if song.genre and song.genre.strip().lower() == filter_genre.lower()]
        if filter_artist:
            songs = [song for song in songs if song.artiste and song.artiste.strip().lower() == filter_artist.lower()]

        # Tous les genres uniques
        all_genres = set()
        for song in all_songs:
            if song.genre:
                all_genres.add(song.genre.strip().lower())
        all_genres = sorted(all_genres)

        # Tous les artistes uniques
        all_artists = set()
        for song in all_songs:
            if song.artiste:
                all_artists.add(song.artiste.strip())
        all_artists = sorted(all_artists, key=str.casefold)

        return render_template(
            "admin_catalog.html",
            songs=songs,
            query=query,
            filter_genre=filter_genre,
            filter_artist=filter_artist,
            all_genres=all_genres,
            all_artists=all_artists,
        )

    return app
