#!/usr/bin/env python3
"""Create the first administrator for MusicVerse.

This script must be run only once to create the first admin user.
It handles the migration of data from the legacy_user (if it exists) to the new admin.

Requirements:
- No existing real admin user (is_admin=TRUE with valid password hash)
- Legacy user (if exists) must have placeholder password hash

The script will:
1. Ask for username, email, and password (with confirmation)
2. Check that no real admin exists
3. Create the new admin user
4. If legacy_user (ID=1) exists with placeholder hash:
   - Transfer all user_favorites from legacy_user to new admin
   - Reassign all songs with created_by=1 to new admin
   - Delete legacy_user
5. Print confirmation

Security:
- No password in code, arguments, or logs
- Password is read interactively via getpass
- Password is hashed with Werkzeug's configured password-hashing method

Supports both SQLite and PostgreSQL databases.
"""

import getpass
import sys
from werkzeug.security import generate_password_hash

from musicverse.core.database import get_db_connection, exec_sql, DB_ENGINE

# Placeholder hash used by legacy migration
LEGACY_PLACEHOLDER_HASH = "legacy_hash_placeholder"


def has_real_admin():
    """Check if a real admin user exists (with valid password hash)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor,
            "SELECT id FROM users WHERE is_admin = ? AND password_hash != ?",
            (True, LEGACY_PLACEHOLDER_HASH))
        return cursor.fetchone() is not None


def create_first_admin(username, email, password_hash):
    """Atomically create the first admin and adopt the legacy account data."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        legacy_user_id = None
        transferred_favorites = 0
        reassigned_songs = 0

        try:
            conn.execute("BEGIN IMMEDIATE" if DB_ENGINE == "sqlite" else "BEGIN")

            # Check for existing admin
            exec_sql(cursor,
                "SELECT id FROM users WHERE is_admin = ? AND password_hash != ? LIMIT 1",
                (True, LEGACY_PLACEHOLDER_HASH))
            existing_admin = cursor.fetchone()
            if existing_admin:
                conn.rollback()
                raise RuntimeError("Un administrateur existe déjà.")

            # Check for legacy user
            exec_sql(cursor,
                "SELECT id FROM users WHERE id = ? AND password_hash = ?",
                (1, LEGACY_PLACEHOLDER_HASH))
            legacy_user = cursor.fetchone()

            # Create new admin
            from musicverse.core.database import insert_and_get_id
            if DB_ENGINE == "sqlite":
                new_admin_id = insert_and_get_id(
                    cursor, "users",
                    "username, email, password_hash, is_admin",
                    "?, ?, ?, ?",
                    (username, email, password_hash, True)
                )
            else:
                new_admin_id = insert_and_get_id(
                    cursor, "users",
                    "username, email, password_hash, is_admin",
                    "?, ?, ?, ?",
                    (username, email, password_hash, True)
                )

            if legacy_user:
                legacy_user_id = legacy_user["id"]
                print("  → Transfert des données du compte provisoire (legacy_user)...")

                # Transfer favorites
                from musicverse.core.database import DB_ENGINE
                if DB_ENGINE == "sqlite":
                    exec_sql(cursor,
                        "INSERT OR IGNORE INTO user_favorites (user_id, song_id, created_at) "
                        "SELECT ?, song_id, created_at FROM user_favorites WHERE user_id = ?",
                        (new_admin_id, legacy_user_id))
                else:
                    exec_sql(cursor,
                        "INSERT INTO user_favorites (user_id, song_id, created_at) "
                        "SELECT ?, song_id, created_at FROM user_favorites WHERE user_id = ? "
                        "ON CONFLICT DO NOTHING",
                        (new_admin_id, legacy_user_id))
                transferred_favorites = cursor.rowcount

                # Reassign songs
                exec_sql(cursor,
                    "UPDATE songs SET created_by = ? WHERE created_by = ?",
                    (new_admin_id, legacy_user_id))
                reassigned_songs = cursor.rowcount

                # Delete legacy user
                exec_sql(cursor, "DELETE FROM users WHERE id = ?", (legacy_user_id,))

            conn.commit()

            return {
                "admin_id": new_admin_id,
                "legacy_user_id": legacy_user_id,
                "transferred_favorites": transferred_favorites,
                "reassigned_songs": reassigned_songs,
            }

        except Exception:
            conn.rollback()
            raise


def main():
    """Main function to create the first admin."""
    print("=" * 60)
    print("Création du premier administrateur MusicVerse")
    print("=" * 60)
    
    # Check if a real admin already exists
    if has_real_admin():
        print("\n❌ ERREUR : Un administrateur existe déjà.")
        print("   Cette commande ne peut être exécutée qu'une seule fois.")
        sys.exit(1)
    
    # Get user input
    print("\nSaisissez les informations du premier administrateur :")
    
    username = input("  Nom d'utilisateur : ").strip()
    if not username:
        print("\n❌ Erreur : Le nom d'utilisateur est obligatoire.")
        sys.exit(1)
    
    email = input("  Adresse e-mail : ").strip()
    if not email:
        print("\n❌ Erreur : L'adresse e-mail est obligatoire.")
        sys.exit(1)
    
    password = getpass.getpass("  Mot de passe : ")
    if len(password) < 8:
        print("\n❌ Erreur : Le mot de passe doit contenir au moins 8 caractères.")
        sys.exit(1)
    
    confirm_password = getpass.getpass("  Confirmer le mot de passe : ")
    if password != confirm_password:
        print("\n❌ Erreur : Les mots de passe ne correspondent pas.")
        sys.exit(1)
    
    # Check if user already exists
    with get_db_connection() as conn:
        cursor = conn.cursor()
        exec_sql(cursor, "SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            print("\n❌ Erreur : Ce nom d'utilisateur est déjà utilisé.")
            sys.exit(1)
        
        exec_sql(cursor, "SELECT id FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            print("\n❌ Erreur : Cette adresse e-mail est déjà utilisée.")
            sys.exit(1)
    
    # Hash the password
    password_hash = generate_password_hash(password)
    
    # Create the admin
    print("\nCréation du compte administrateur...")
    try:
        result = create_first_admin(username, email, password_hash)
        admin_id = result["admin_id"]
        print(f"\n✅ SUCCESS : Administrateur créé avec succès !")
        print(f"   ID : {admin_id}")
        print(f"   Nom : {username}")
        print(f"   Email : {email}")
        
        if result["legacy_user_id"] is not None:
            print("\n   ⚠️  Le compte provisoire (legacy_user) a été migré et supprimé.")
            print(f"   Favoris transférés : {result['transferred_favorites']}")
            print(f"   Chansons réattribuées : {result['reassigned_songs']}")
        else:
            print("\n   ℹ️  Aucun compte provisoire à migrer.")
        
    except Exception as e:
        print(f"\n❌ ERREUR : {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
