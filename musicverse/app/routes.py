"""Flask routes for MusicVerse web interface.

Provides the Bibliothèque page with song listing, search, and favorite toggling.
Provides the Playlists page with playlist listing, creation, and details.
"""
import os
from functools import wraps
from pathlib import Path
from urllib.parse import unquote, urlsplit

from flask import (
    Blueprint, abort, flash, jsonify, redirect, render_template, request,
    send_from_directory, url_for,
)
from flask_login import current_user, login_required
from ..core.database import REPO_ROOT
from ..core.models import Playlist
from ..core.services import (
    attach_song_cover,
    attach_song_audio,
    get_all_songs_service,
    get_favorites,
    get_song_by_id,
    search_songs,
    toggle_favorite,
    get_all_playlists_service,
    create_playlist_service,
    add_song_to_playlist_service,
    remove_song_from_playlist_service,
    get_playlist_by_id,
    get_playlist_songs,
    create_song,
    update_song,
    delete_song,
    delete_playlist_service,
    update_playlist_service,
)

AUDIO_UPLOAD_DIR = os.path.join(REPO_ROOT, "musicverse_audio")
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".flac", ".webm"}
AUDIO_MIME_TYPES = {
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg",
    ".oga": "audio/ogg", ".opus": "audio/ogg", ".m4a": "audio/mp4",
    ".aac": "audio/aac", ".flac": "audio/flac", ".webm": "audio/webm",
}
ALLOWED_COVER_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# Allowed redirect prefixes for security
ALLOWED_REDIRECT_PREFIXES = ('/', '/library', '/playlists', '/auth', '/admin')


def admin_required(view):
    """Block catalog-management routes for non-admin accounts."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated or not getattr(current_user, "is_admin", False):
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view

# Create the Bibliothèque blueprint
library_bp = Blueprint('library', __name__, url_prefix='/library',
                        template_folder='templates',
                        static_folder='static')


@library_bp.route('/')
@login_required
def library():
    """Display the library page with all songs."""
    query = request.args.get('q', '')
    
    if query:
        songs = search_songs(query)
    else:
        songs = get_all_songs_service()
    
    return render_template('library.html', songs=songs, query=query)


@library_bp.route('/search')
@login_required
def library_search():
    """Search endpoint - redirects to library with query parameter."""
    query = request.args.get('q', '')
    return redirect(url_for('library.library', q=query))


@library_bp.route('/add_song', methods=['GET', 'POST'])
@login_required
@admin_required
def add_song():
    """Create a song from its basic metadata and an optional MP3 file."""
    if request.method != 'POST':
        return redirect(url_for('admin_catalog'))

    titre = request.form.get('titre', '').strip()
    artiste = request.form.get('artiste', '').strip()
    album = request.form.get('album', '').strip() or None
    genre = request.form.get('genre', '').strip()
    uploaded_file = request.files.get('audio_file')
    has_audio = bool(uploaded_file and uploaded_file.filename)

    errors = []
    if not titre:
        errors.append("Le titre est obligatoire.")
    if not artiste:
        errors.append("L'artiste est obligatoire.")
    if not genre:
        errors.append("Le genre musical est obligatoire.")
    if has_audio and Path(uploaded_file.filename).suffix.lower() != '.mp3':
        errors.append("Le fichier audio doit être au format MP3.")

    if errors:
        for error in errors:
            flash(error, 'error')
        return redirect(url_for('admin_catalog', show_add=1))

    new_song = None
    saved_audio_path = None
    try:
        new_song = create_song(titre, artiste, album, genre, created_by=current_user.id)
        if has_audio:
            os.makedirs(AUDIO_UPLOAD_DIR, exist_ok=True)
            audio_filename = f"{new_song.id}.mp3"
            saved_audio_path = os.path.join(AUDIO_UPLOAD_DIR, audio_filename)
            uploaded_file.save(saved_audio_path)
            attach_song_audio(new_song.id, audio_filename)

        flash(f"Chanson « {new_song.titre} » ajoutée avec succès !", "success")
        return redirect(url_for('admin_catalog'))
    except Exception as error:
        if saved_audio_path and os.path.isfile(saved_audio_path):
            os.remove(saved_audio_path)
        if new_song is not None:
            try:
                delete_song(new_song.id)
            except Exception:
                pass
        flash(f"Erreur lors de l'ajout : {error}", 'error')
        return redirect(url_for('admin_catalog', show_add=1))


@library_bp.route('/edit_song/<int:song_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_song(song_id):
    """Edit the title, artist, album, and genre."""
    song = get_song_by_id(song_id)
    if song is None:
        flash(f"La chanson avec l'ID {song_id} n'existe pas", "error")
        return redirect(url_for('admin_catalog'))

    if request.method == 'POST':
        titre = request.form.get('titre', '').strip()
        artiste = request.form.get('artiste', '').strip()
        album = request.form.get('album', '').strip() or None
        genre = request.form.get('genre', '').strip()
        try:
            updated_song = update_song(song_id, titre, artiste, album, genre)
            flash(f"Chanson {updated_song.titre} modifiee avec succes !", "success")
        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for('admin_catalog', edit_song_id=song_id))
        except Exception as error:
            flash(f"Erreur lors de la modification : {error}", "error")
            return redirect(url_for('admin_catalog', edit_song_id=song_id))
        return redirect(url_for('admin_catalog'))

    return redirect(url_for('admin_catalog', edit_song_id=song_id))


@library_bp.route('/delete_song/<int:song_id>', methods=['POST'])
@login_required
@admin_required
def delete_song_route(song_id):
    """Delete a song from the library."""
    try:
        song = get_song_by_id(song_id)
        if song is None:
            return jsonify({'success': False, 'error': f"La chanson avec l'ID {song_id} n'existe pas"}), 404
        
        delete_song(song_id)
        return jsonify({'success': True, 'message': f"Chanson « {song.titre} » supprimée avec succès"})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f"Erreur lors de la suppression: {str(e)}"}), 500


@library_bp.route('/toggle_favorite/<int:song_id>', methods=['POST'])
@login_required
def toggle_favorite_route(song_id):
    """Toggle the favorite status of a song.
    
    Returns JSON with the new favorite status.
    """
    try:
        new_status = toggle_favorite(song_id)
        return jsonify({
            'success': True,
            'song_id': song_id,
            'is_favorite': new_status
        })
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'An error occurred while toggling favorite'
        }), 500


@library_bp.route('/upload-audio/<int:song_id>', methods=['POST'])
@login_required
@admin_required
def upload_song_audio(song_id):
    """Store a user's audio file locally and associate it with a song."""
    song = get_song_by_id(song_id)
    if song is None:
        abort(404)

    uploaded_file = request.files.get('audio_file')
    extension = Path(uploaded_file.filename or '').suffix.lower() if uploaded_file else ''
    if uploaded_file is None or not uploaded_file.filename:
        flash("Choisis d’abord un fichier audio.", "error")
        return _safe_audio_return()
    if extension not in ALLOWED_AUDIO_EXTENSIONS:
        flash("Format audio accepté : MP3, WAV, OGG, OPUS, M4A, AAC, FLAC ou WEBM.", "error")
        return _safe_audio_return()

    os.makedirs(AUDIO_UPLOAD_DIR, exist_ok=True)
    audio_filename = f"{song_id}{extension}"
    target_path = os.path.join(AUDIO_UPLOAD_DIR, audio_filename)
    uploaded_file.save(target_path)
    attach_song_audio(song_id, audio_filename)

    if song.audio_file and song.audio_file != audio_filename:
        previous_path = os.path.join(AUDIO_UPLOAD_DIR, os.path.basename(song.audio_file))
        if os.path.isfile(previous_path):
            os.remove(previous_path)

    flash(f"Audio associé à « {song.titre} ». Tu peux maintenant le lancer.", "success")
    return _safe_audio_return()


@library_bp.route('/audio/<int:song_id>')
@login_required
def serve_song_audio(song_id):
    """Stream an audio file previously uploaded for a song."""
    song = get_song_by_id(song_id)
    if song is None or not song.audio_file:
        abort(404)
    extension = Path(song.audio_file).suffix.lower()
    return send_from_directory(
        AUDIO_UPLOAD_DIR,
        os.path.basename(song.audio_file),
        mimetype=AUDIO_MIME_TYPES.get(extension, "application/octet-stream"),
        conditional=True,
    )


@library_bp.route('/upload-cover/<int:song_id>', methods=['POST'])
@login_required
@admin_required
def upload_song_cover(song_id):
    """Store a user's album cover image locally."""
    song = get_song_by_id(song_id)
    if song is None:
        abort(404)

    uploaded_file = request.files.get('cover_file')
    extension = Path(uploaded_file.filename or '').suffix.lower() if uploaded_file else ''
    if uploaded_file is None or not uploaded_file.filename:
        flash("Choisis une image de pochette.", "error")
        return _safe_audio_return()
    if extension not in ALLOWED_COVER_EXTENSIONS:
        flash("Format de pochette accepté : JPG, PNG, WEBP ou GIF.", "error")
        return _safe_audio_return()

    os.makedirs(AUDIO_UPLOAD_DIR, exist_ok=True)
    cover_filename = f"cover-{song_id}{extension}"
    uploaded_file.save(os.path.join(AUDIO_UPLOAD_DIR, cover_filename))
    attach_song_cover(song_id, cover_filename)

    if song.cover_file and song.cover_file != cover_filename:
        previous_path = os.path.join(AUDIO_UPLOAD_DIR, os.path.basename(song.cover_file))
        if os.path.isfile(previous_path):
            os.remove(previous_path)

    flash(f"Pochette ajoutée à « {song.titre} ».", "success")
    return _safe_audio_return()


@library_bp.route('/cover/<int:song_id>')
@login_required
def serve_song_cover(song_id):
    """Serve a cover image previously uploaded for a song."""
    song = get_song_by_id(song_id)
    if song is None or not song.cover_file:
        abort(404)
    extension = Path(song.cover_file).suffix.lower()
    mime_type = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}.get(extension)
    return send_from_directory(
        AUDIO_UPLOAD_DIR,
        os.path.basename(song.cover_file),
        mimetype=mime_type,
        conditional=True,
    )


def _safe_audio_return():
    """Redirect to an internal library or playlist page after an upload."""
    destination = request.form.get('return_to', '')
    if not destination:
        return redirect(url_for('library.library'))

    fallback = url_for('library.library')
    # Validate both the supplied and repeatedly decoded forms to prevent encoded
    # separators, backslashes, controls, or protocol-relative URLs bypassing checks.
    decoded = destination
    while True:
        if any(ord(char) < 32 or ord(char) == 127 or char in '\\"<>' for char in decoded):
            return redirect(fallback)
        try:
            parsed = urlsplit(decoded)
        except ValueError:
            return redirect(fallback)
        if parsed.scheme or parsed.netloc or not parsed.path.startswith('/') or parsed.path.startswith('//'):
            return redirect(fallback)
        if '//' in parsed.path or (len(decoded) > 1 and decoded[1] in ('@', '#')):
            return redirect(fallback)
        if not any(parsed.path == prefix or parsed.path.startswith(prefix + '/') for prefix in ALLOWED_REDIRECT_PREFIXES):
            return redirect(fallback)
        next_decoded = unquote(decoded)
        if next_decoded == decoded:
            break
        decoded = next_decoded

    return redirect(destination)


# Create the Playlists blueprint
playlists_bp = Blueprint('playlists', __name__, url_prefix='/playlists',
                         template_folder='templates',
                         static_folder='static')

@playlists_bp.route('/')
@login_required
def list_playlists():
    """Display all playlists and their song counts."""
    playlists = get_all_playlists_service()
    playlists_with_count = []
    for playlist in playlists:
        playlists_with_count.append({
            'id': playlist.id,
            'nom': playlist.nom,
            'song_count': len(get_playlist_songs(playlist.id)),
        })
    favorites_count = len(get_favorites())
    return render_template('playlists.html', playlists=playlists_with_count, favorites_count=favorites_count)


@playlists_bp.route('/favorites')
@login_required
def view_favorites_playlist():
    """Display all favorite songs as a virtual playlist."""
    # Create a virtual playlist object
    favorites_playlist = Playlist(
        id=0,  # Special ID for favorites
        nom="Favoris"
    )
    
    songs = get_favorites()
    song_ids = {song.id for song in songs}
    available_songs = [song for song in get_all_songs_service() if song.id not in song_ids]
    
    return render_template(
        'playlist_detail.html', 
        playlist=favorites_playlist, 
        songs=songs,
        available_songs=available_songs,
        is_favorites=True
    )


@playlists_bp.route('/create', methods=['POST'])
@login_required
def create_playlist():
    """Create an empty playlist; songs can be added from its detail page."""
    name = request.form.get('name', '').strip()
    try:
        playlist = create_playlist_service(name)
        return redirect(url_for('playlists.view_playlist', playlist_id=playlist.id))
    except Exception as error:
        flash(f"Impossible de creer la playlist : {error}", "error")
        return redirect(url_for('playlists.list_playlists'))


@playlists_bp.route('/<int:playlist_id>/add-song', methods=['POST'])
@login_required
def add_song_to_playlist(playlist_id):
    """Add one existing library song to a playlist."""
    try:
        song_id = int(request.form.get('song_id', ''))
        add_song_to_playlist_service(playlist_id, song_id)
        flash("Chanson ajoutee a la playlist.", "success")
    except (ValueError, TypeError) as error:
        flash(f"Impossible d'ajouter cette chanson : {error}", "error")
    return redirect(url_for('playlists.view_playlist', playlist_id=playlist_id))


@playlists_bp.route('/<int:playlist_id>/remove-song/<int:song_id>', methods=['POST'])
@login_required
def remove_playlist_song(playlist_id, song_id):
    """Remove a song from a playlist without deleting it from the library."""
    remove_song_from_playlist_service(playlist_id, song_id)
    return redirect(url_for('playlists.view_playlist', playlist_id=playlist_id))


@playlists_bp.route('/<int:playlist_id>')
@login_required
def view_playlist(playlist_id):
    """View the songs in a playlist."""
    playlist = get_playlist_by_id(playlist_id)
    if playlist is None:
        abort(404)
    
    songs = get_playlist_songs(playlist_id)
    song_ids = {song.id for song in songs}
    available_songs = [song for song in get_all_songs_service() if song.id not in song_ids]
    return render_template(
        'playlist_detail.html', playlist=playlist, songs=songs,
        available_songs=available_songs,
    )


@playlists_bp.route('/<int:playlist_id>/delete', methods=['POST'])
@login_required
def delete_playlist_route(playlist_id):
    """Delete a playlist."""
    try:
        delete_playlist_service(playlist_id)
        return jsonify({'success': True, 'message': 'Playlist supprimée avec succès'})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@playlists_bp.route('/<int:playlist_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_playlist(playlist_id):
    """Edit a playlist's name."""
    playlist = get_playlist_by_id(playlist_id)
    if playlist is None:
        flash(f"La playlist avec l'ID {playlist_id} n'existe pas", "error")
        return redirect(url_for('playlists.list_playlists'))
    
    if request.method == 'POST':
        new_name = request.form.get('name', '').strip()
        try:
            update_playlist_service(playlist_id, new_name)
            flash("Playlist modifiée avec succès.", "success")
            return redirect(url_for('playlists.view_playlist', playlist_id=playlist_id))
        except ValueError as e:
            flash(f"Erreur: {e}", "error")
    
    return render_template(
        'playlists.html',
        playlists=get_all_playlists_service(),
        edit_playlist_id=playlist_id,
        edit_playlist_form={'name': playlist.nom},
    )
