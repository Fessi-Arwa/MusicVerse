#!/usr/bin/env python3
"""Migration tool: Export SQLite data to PostgreSQL.

This script exports data from an existing SQLite database (musicverse.db)
and generates SQL commands to import it into a PostgreSQL database.

IMPORTANT: This script does NOT execute any migrations. It only generates
SQL statements that can be reviewed and executed manually.

Usage:
    python -m musicverse.cli.migrate_to_postgres

This will:
1. Read data from the current SQLite database (musicverse.db or MUSICVERSE_DB_PATH)
2. Generate PostgreSQL-compatible CREATE TABLE and INSERT statements
3. Write the SQL to a file: postgres_migration_YYYYMMDD_HHMMSS.sql
4. Print instructions for applying the migration

To apply the migration:
    psql -h your_host -U your_user -d your_db -f postgres_migration_*.sql

Requirements:
    - psycopg2-binary must be installed for PostgreSQL support
    - The source SQLite database must exist
    - The target PostgreSQL database must be created beforehand

Security:
    - The generated SQL file contains all data including user passwords
    - Keep the generated file secure and delete it after use
    - This script never connects to PostgreSQL; it only generates SQL
"""

import os
import sys
import sqlite3
from datetime import datetime
from pathlib import Path

# MusicVerse specific imports
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_PATH = os.path.join(REPO_ROOT, "musicverse.db")
DB_PATH = os.path.abspath(os.environ.get("MUSICVERSE_DB_PATH") or DEFAULT_DB_PATH)

# PostgreSQL type mappings
SQLITE_TO_PG_TYPE = {
    "INTEGER": "BIGINT",
    "TEXT": "TEXT",
    "BOOLEAN": "BOOLEAN",
    "REAL": "REAL",
    "BLOB": "BYTEA",
    "": "TEXT",  # Default for unknown types
}


def get_sqlite_schema(conn) -> dict:
    """Get the schema of all tables from SQLite database."""
    cursor = conn.cursor()
    schema = {}
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    tables = [row[0] for row in cursor.fetchall()]
    
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table})")
        columns = []
        for col in cursor.fetchall():
            col_name = col[1]
            col_type = col[2].upper()
            not_null = col[3] != 0
            pk = col[5] != 0
            default_value = col[4]
            
            pg_type = SQLITE_TO_PG_TYPE.get(col_type, "TEXT")
            
            column_def = {
                "name": col_name,
                "type": pg_type,
                "not_null": not_null,
                "primary_key": pk,
                "default": default_value,
            }
            columns.append(column_def)
        
        # Get primary key info
        cursor.execute(f"PRAGMA table_info({table})")
        pk_columns = [col[1] for col in cursor.fetchall() if col[5] != 0]
        
        # Get foreign keys
        cursor.execute(f"PRAGMA foreign_key_list({table})")
        foreign_keys = []
        for fk in cursor.fetchall():
            foreign_keys.append({
                "id": fk[0],
                "from": fk[3],
                "to": fk[2],
                "table": fk[1],
            })
        
        schema[table] = {
            "columns": columns,
            "primary_key": pk_columns,
            "foreign_keys": foreign_keys,
        }
    
    return schema


def generate_pg_create_table(table_name: str, table_schema: dict) -> str:
    """Generate PostgreSQL CREATE TABLE statement."""
    lines = []
    col_defs = []
    
    for col in table_schema["columns"]:
        col_def = f"{col['name']} {col['type']}"
        if col["not_null"]:
            col_def += " NOT NULL"
        if col["default"]:
            # Handle SQLite defaults that need conversion
            default = col["default"]
            if default == "'1'":
                default = "TRUE"
            elif default == "'0'":
                default = "FALSE"
            elif default == "''":
                default = "''"
            elif default == "CURRENT_TIMESTAMP":
                default = "CURRENT_TIMESTAMP"
            else:
                # Remove quotes for non-string defaults
                if default.startswith("'") and default.endswith("'"):
                    default = default[1:-1]
            col_def += f" DEFAULT {default}"
        col_defs.append(col_def)
    
    # Add primary key
    pk_cols = table_schema["primary_key"]
    if len(pk_cols) == 1:
        # Single column primary key - add inline
        for i, col in enumerate(table_schema["columns"]):
            if col["primary_key"]:
                col_defs[i] += " PRIMARY KEY"
    elif len(pk_cols) > 1:
        # Composite primary key - add at the end
        pk_str = ", ".join(pk_cols)
        col_defs.append(f"PRIMARY KEY ({pk_str})")
    
    # Build CREATE TABLE statement
    create_stmt = f"CREATE TABLE {table_name} (\n    " + ",\n    ".join(col_defs) + ",\n);"
    
    # Add foreign keys
    for fk in table_schema["foreign_keys"]:
        create_stmt += f"\nALTER TABLE {table_name} ADD CONSTRAINT fk_{table_name}_{fk['id']} "
        create_stmt += f"FOREIGN KEY ({fk['from']}) REFERENCES {fk['table']}({fk['to']}) ON DELETE CASCADE;"
    
    return create_stmt


def generate_pg_insert_statements(conn, table_name: str) -> list:
    """Generate PostgreSQL INSERT statements for all data in a table."""
    cursor = conn.cursor()
    statements = []
    
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    
    if not rows:
        return statements
    
    # Get column names
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [col[1] for col in cursor.fetchall()]
    
    for row in rows:
        # Build parameter list
        params = []
        for val in row:
            if val is None:
                params.append("NULL")
            elif isinstance(val, bool):
                params.append("TRUE" if val else "FALSE")
            elif isinstance(val, (int, float)):
                params.append(str(val))
            else:
                # Escape single quotes and convert to PostgreSQL string
                val_str = str(val).replace("'", "''")
                params.append(f"'{val_str}'")
        
        param_str = ", ".join(params)
        col_str = ", ".join(columns)
        statements.append(f"INSERT INTO {table_name} ({col_str}) VALUES ({param_str});")
    
    return statements


def generate_migration_sql() -> str:
    """Generate complete PostgreSQL migration SQL from SQLite database."""
    # Connect to SQLite database
    if not os.path.exists(DB_PATH):
        print(f"Error: SQLite database not found at {DB_PATH}")
        print("Set MUSICVERSE_DB_PATH environment variable to specify the path.")
        sys.exit(1)
    
    print(f"Reading SQLite database from: {DB_PATH}")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    try:
        # Get schema
        schema = get_sqlite_schema(conn)
        
        # Generate SQL
        sql_lines = []
        sql_lines.append("-- PostgreSQL Migration from MusicVerse SQLite")
        sql_lines.append("-- Generated on: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        sql_lines.append("-- WARNING: This file contains all data including user passwords!")
        sql_lines.append("-- Keep it secure and delete after use.")
        sql_lines.append("")
        
        # Create tables
        sql_lines.append("-- ============================================")
        sql_lines.append("-- Table Definitions")
        sql_lines.append("-- ============================================")
        sql_lines.append("")
        
        # Create tables in dependency order
        table_order = [
            "app_migrations",
            "songs",
            "users",
            "playlists",
            "user_favorites",
            "playlist_songs",
        ]
        
        for table in table_order:
            if table in schema:
                create_sql = generate_pg_create_table(table, schema[table])
                sql_lines.append(create_sql)
                sql_lines.append("")
        
        # Insert data
        sql_lines.append("-- ============================================")
        sql_lines.append("-- Data Insertion")
        sql_lines.append("-- ============================================")
        sql_lines.append("")
        
        for table in table_order:
            if table in schema:
                inserts = generate_pg_insert_statements(conn, table)
                if inserts:
                    sql_lines.append(f"-- Data for {table}")
                    sql_lines.extend(inserts)
                    sql_lines.append("")
        
        return "\n".join(sql_lines)
        
    finally:
        conn.close()


def main():
    """Main function to generate migration SQL."""
    print("=" * 70)
    print("MusicVerse SQLite to PostgreSQL Migration Tool")
    print("=" * 70)
    print()
    print("This tool generates SQL statements to migrate your data from")
    print("SQLite to PostgreSQL. It does NOT execute any changes.")
    print()
    
    # Check if psycopg2 is available
    try:
        import psycopg2
        print("✓ psycopg2 is installed")
    except ImportError:
        print("⚠ psycopg2 is NOT installed (needed for PostgreSQL)")
        print("  Install with: pip install psycopg2-binary")
        print()
    
    # Generate migration SQL
    try:
        migration_sql = generate_migration_sql()
    except Exception as e:
        print(f"❌ Error generating migration: {e}")
        sys.exit(1)
    
    # Write to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"postgres_migration_{timestamp}.sql"
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(migration_sql)
    
    print()
    print(f"✅ Migration SQL generated: {output_file}")
    print()
    print("To apply the migration:")
    print(f"  1. Create your PostgreSQL database")
    print("  2. Set DATABASE_URL environment variable:")
    print("     export DATABASE_URL=postgresql://user:password@host:port/dbname")
    print("  3. Run: psql $DATABASE_URL -f " + output_file)
    print()
    print("IMPORTANT:")
    print("  - Review the SQL file before executing it")
    print("  - The file contains sensitive data (passwords)")
    print("  - Keep it secure and delete after migration")
    print("  - After migration, test thoroughly before using in production")
    print()
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
