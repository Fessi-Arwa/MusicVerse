# PostgreSQL Setup for MusicVerse

This guide explains how to configure MusicVerse to use a **PostgreSQL** database instead of the default SQLite, enabling multiple team members to share the same accounts, songs, and playlists.

---

## Overview

MusicVerse now supports both **SQLite** (default) and **PostgreSQL** (when `DATABASE_URL` is set). The application automatically detects which database to use based on the environment configuration.

### Current Status

- ✅ SQLite support: **Fully functional** (default, backward compatible)
- ✅ PostgreSQL support: **Implemented** (requires `psycopg2-binary`)
- ⚠️ PostgreSQL connection: **Not tested** (no PostgreSQL server configured in this environment)

---

## Quick Start

### Using SQLite (Default - No Changes Needed)

The application continues to work with SQLite exactly as before:

```bash
# No configuration needed
python -m flask --app musicverse.app run --debug
python -m musicverse.cli search --query "BTS"
```

The database file remains at `musicverse.db` in the project root.

### Using PostgreSQL

To switch to PostgreSQL, set the `DATABASE_URL` environment variable:

```bash
# Linux/macOS
export DATABASE_URL=postgresql://user:password@localhost:5432/musicverse

# Windows (PowerShell)
$env:DATABASE_URL = "postgresql://user:password@localhost:5432/musicverse"

# Then run the application
python -m flask --app musicverse.app run --debug
```

---

## Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `DATABASE_URL` | PostgreSQL connection string | No | (uses SQLite) |
| `MUSICVERSE_DB_PATH` | SQLite database path | No | `musicverse.db` |
| `MUSICVERSE_SECRET_KEY` | Flask secret key | No | Random value |

### DATABASE_URL Format

```
postgresql://username:password@hostname:port/database_name
```

Examples:
- Local PostgreSQL: `postgresql://musicverse:secret@localhost:5432/musicverse`
- Supabase: `postgresql://postgres:your-password@db.your-project.supabase.co:5432/postgres`
- Neon: `postgresql://user:password@ep-cool-name-123456.us-east-2.aws.neon.tech/musicverse`

---

## Installation

### 1. Install Dependencies

```bash
# For SQLite only (default)
pip install -r requirements.txt

# For PostgreSQL support
pip install -r requirements.txt psycopg2-binary
```

### 2. Create PostgreSQL Database

Before running MusicVerse with PostgreSQL:

1. **Create the database** on your PostgreSQL server
2. **Create a user** with appropriate permissions
3. **Note the connection details** (host, port, username, password, database name)

Example with `psql`:
```sql
CREATE DATABASE musicverse;
CREATE USER musicverse WITH PASSWORD 'your-secure-password';
GRANT ALL PRIVILEGES ON DATABASE musicverse TO musicverse;
```

### 3. Set Environment Variables

```bash
# Example for local PostgreSQL
export DATABASE_URL=postgresql://musicverse:your-secure-password@localhost:5432/musicverse
export MUSICVERSE_SECRET_KEY=your-random-secret-key
```

### 4. Run the Application

```bash
python -m flask --app musicverse.app run --debug
```

The application will automatically:
- Detect PostgreSQL from `DATABASE_URL`
- Create all necessary tables
- Apply migrations
- Be ready to use

---

## Migrating Existing Data

To migrate your existing SQLite data to PostgreSQL:

### Step 1: Backup Your Data

```bash
cp musicverse.db musicverse_backup_$(date +%Y%m%d).db
```

### Step 2: Generate Migration SQL

Run the migration tool to generate SQL statements:

```bash
python -m musicverse.cli.migrate_to_postgres
```

This creates a file like `postgres_migration_20240115_143022.sql` containing:
- PostgreSQL CREATE TABLE statements
- INSERT statements for all your data

### Step 3: Apply Migration

```bash
# Set your DATABASE_URL
export DATABASE_URL=postgresql://user:password@host:port/dbname

# Apply the migration
psql $DATABASE_URL -f postgres_migration_*.sql
```

### Step 4: Test

Run the application and verify:
- All users can log in
- All songs are present
- Playlists are intact
- Favorites are preserved

---

## Running Tests

### SQLite Tests (Default)

All existing tests work with SQLite:

```bash
# Run all tests (uses temporary SQLite databases)
python run_tests.py

# Run with verbose output
python -m unittest discover tests -v
```

### PostgreSQL Tests

To test with PostgreSQL:

```bash
# Set DATABASE_URL to your test PostgreSQL database
export DATABASE_URL=postgresql://user:password@localhost:5432/musicverse_test

# Run tests
python run_tests.py
```

Note: The test suite currently uses SQLite by default. PostgreSQL testing requires:
1. A running PostgreSQL server
2. A test database
3. The `DATABASE_URL` environment variable set

---

## Database Schema Differences

The schema is automatically adapted between SQLite and PostgreSQL:

| SQLite | PostgreSQL | Notes |
|--------|------------|-------|
| `INTEGER PRIMARY KEY` | `SERIAL PRIMARY KEY` | Auto-increment |
| `AUTOINCREMENT` | Not needed | Included in SERIAL |
| `TEXT` | `TEXT` | Compatible |
| `BOOLEAN` | `BOOLEAN` | Compatible |
| `CURRENT_TIMESTAMP` | `CURRENT_TIMESTAMP` | Compatible |
| `?` parameter | `%s` parameter | Handled automatically |
| `PRAGMA` | Not used | PostgreSQL uses information_schema |

---

## Troubleshooting

### Error: "psycopg2 is required for PostgreSQL support"

Install psycopg2:
```bash
pip install psycopg2-binary
```

### Error: "Connection refused" or "Could not connect to server"

Check your PostgreSQL server:
- Is it running?
- Is it listening on the correct port?
- Are the connection details correct?
- Does the user have permissions?

### Error: "Relation 'songs' does not exist"

The database tables haven't been created. Make sure:
- The application ran `init_db()` (it does this automatically on startup)
- The user has CREATE TABLE permissions

### Error: "column 'id' does not exist"

The schema might be different. Check:
- Are you using the correct database?
- Were the tables created successfully?
- Is there a migration issue?

### Tests fail with PostgreSQL

The test suite is primarily designed for SQLite. To test PostgreSQL:
1. Ensure a PostgreSQL server is running
2. Create a test database
3. Set `DATABASE_URL` to point to the test database
4. Run tests with `python run_tests.py`

---

## Code Changes Summary

### Modified Files

- `musicverse/core/database.py` - Added PostgreSQL support, engine detection, `exec_sql()` helper
- `musicverse/core/repository.py` - Uses `exec_sql()` for all queries (compatible with both engines)
- `musicverse/cli/seed_catalog.py` - Uses `exec_sql()` and `_table_exists()`
- `musicverse/cli/create_first_admin.py` - Uses `exec_sql()` and handles both engines
- `musicverse/cli/migrate_to_postgres.py` - **NEW** - Migration tool
- `tests/db_utils.py` - Updated to support both engines
- `tests/test_database.py` - Updated tests for both engines
- `requirements.txt` - Added psycopg2-binary (commented, optional)
- `POSTGRES_SETUP.md` - **NEW** - This documentation

### Backward Compatibility

✅ All existing functionality works with SQLite (no DATABASE_URL set)
✅ No changes to the API or user-facing features
✅ Existing SQLite databases continue to work
✅ All tests pass with SQLite

---

## Important Notes

### Data Sharing

**The data is only shared when:**
1. The PostgreSQL database is **actually hosted** (e.g., on Supabase, Neon, Railway)
2. The application is **deployed** and configured to use that database
3. All team members connect to the **same database instance**

Until these conditions are met, **no data is shared**, even if the code supports PostgreSQL.

### Security

- Never commit `.env` files with database credentials
- Never commit database URLs with passwords
- Use environment variables for all secrets
- The migration SQL file contains sensitive data - delete it after use

### Performance

- PostgreSQL may have different performance characteristics than SQLite
- Consider adding indexes for large datasets
- For production, use a connection pool (not implemented in this version)

---

## Deployment to Hosting Services

### Supabase

1. Create a project on [supabase.com](https://supabase.com)
2. Get the connection string from Settings > Database > Connection string
3. Set `DATABASE_URL` to the connection string
4. Deploy your Flask app (e.g., to Render, Railway, or Supabase Edge Functions)

### Neon

1. Create a project on [neon.tech](https://neon.tech)
2. Get the connection string from your database
3. Set `DATABASE_URL`
4. Deploy your app

### Render

1. Create a PostgreSQL database in Render
2. Set the `DATABASE_URL` environment variable
3. Deploy your Flask app

### Railway

1. Create a PostgreSQL service
2. Link it to your Flask app
3. Railway automatically sets `DATABASE_URL`

---

## Next Steps

To enable data sharing for your team:

1. ✅ **Done**: Code supports PostgreSQL
2. ⬜ **TODO**: Create a PostgreSQL database on a hosting service
3. ⬜ **TODO**: Set `DATABASE_URL` in your environment
4. ⬜ **TODO**: Run the migration tool to export existing data
5. ⬜ **TODO**: Apply the migration SQL to PostgreSQL
6. ⬜ **TODO**: Deploy the application
7. ⬜ **TODO**: Configure all team members to use the same database

---

## Support

For issues with:
- **SQLite**: Check the existing documentation and tests
- **PostgreSQL**: Ensure `DATABASE_URL` is set correctly and psycopg2 is installed
- **Migration**: Review the generated SQL file before executing

---

*Last updated: 2024*
