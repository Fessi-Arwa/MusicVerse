"""Authentication routes for MusicVerse.

Provides login, register, and logout functionality using Flask-Login.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from urllib.parse import unquote, urlsplit

from musicverse.core.repository import (
    create_user,
    get_user_by_username,
    get_user_by_email,
)
# Allowed redirect prefixes for security
ALLOWED_REDIRECT_PREFIXES = ('/', '/library', '/playlists', '/auth', '/admin')

auth_bp = Blueprint('auth', __name__, url_prefix='/auth',
                     template_folder='templates',
                     static_folder='static')


def _safe_next_url(target):
    """Accept only a local absolute path as a post-login destination."""
    if not target:
        return None

    decoded = target
    while True:
        if any(ord(char) < 32 or ord(char) == 127 or char in '\\"<>' for char in decoded):
            return None
        try:
            parsed = urlsplit(decoded)
        except ValueError:
            return None
        if parsed.scheme or parsed.netloc or not parsed.path.startswith('/') or parsed.path.startswith('//'):
            return None
        if '//' in parsed.path or (len(decoded) > 1 and decoded[1] in ('@', '#')):
            return None
        if not any(parsed.path == prefix or parsed.path.startswith(prefix + '/') for prefix in ALLOWED_REDIRECT_PREFIXES):
            return None
        next_decoded = unquote(decoded)
        if next_decoded == decoded:
            break
        decoded = next_decoded

    return target


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page. POST attempts to authenticate the user."""
    if current_user.is_authenticated:
        destination = 'admin_catalog' if current_user.is_admin else 'home'
        return redirect(url_for(destination))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = True if request.form.get('remember') else False

        user = get_user_by_username(username)
        try:
            password_is_valid = bool(
                user and check_password_hash(user.password_hash, password)
            )
        except (ValueError, TypeError):
            # The temporary legacy row contains a placeholder, not a valid hash.
            password_is_valid = False

        if password_is_valid:
            # Use FlaskLoginUser wrapper
            from . import FlaskLoginUser
            flask_user = FlaskLoginUser({
                "id": user.id,
                "username": user.username,
                "is_admin": user.is_admin
            })
            login_user(flask_user, remember=remember)
            
            requested_next = _safe_next_url(
                request.form.get('next') or request.args.get('next')
            )
            requested_path = urlsplit(requested_next).path if requested_next else ''
            if user.is_admin:
                next_page = (
                    requested_next
                    if requested_path.startswith('/admin/')
                    else url_for('admin_catalog')
                )
            else:
                next_page = (
                    requested_next
                    if requested_next and not requested_path.startswith('/admin/')
                    else url_for('home')
                )
            return redirect(next_page)
        
        flash('Identifiants incorrects. Veuillez réessayer.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page. POST creates a new non-admin user."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        errors = []
        if not username:
            errors.append('Le nom d\'utilisateur est obligatoire.')
        if not email:
            errors.append('L\'adresse e-mail est obligatoire.')
        if len(password) < 8:
            errors.append('Le mot de passe doit contenir au moins 8 caractères.')
        if password != confirm_password:
            errors.append('Les mots de passe ne correspondent pas.')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return redirect(url_for('auth.register'))

        # Check if username or email already exists
        if get_user_by_username(username):
            flash('Ce nom d\'utilisateur est déjà pris.', 'error')
            return redirect(url_for('auth.register'))
        
        if get_user_by_email(email):
            flash('Cette adresse e-mail est déjà utilisée.', 'error')
            return redirect(url_for('auth.register'))

        # Create user (always non-admin for public registration)
        password_hash = generate_password_hash(password)
        try:
            new_user = create_user(
                username=username,
                email=email,
                password_hash=password_hash,
                is_admin=False  # Public registration is NEVER admin
            )
            flash('Compte créé avec succès ! Vous pouvez maintenant vous connecter.', 'success')
            return redirect(url_for('auth.login'))
        except Exception:
            # Avoid exposing database details in the response.
            from flask import current_app
            current_app.logger.exception("Account registration failed")
            flash('Impossible de créer le compte. Vérifiez le nom et l’adresse e-mail.', 'error')

    return render_template('auth/register.html')


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Logout and redirect to home."""
    logout_user()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('home'))
