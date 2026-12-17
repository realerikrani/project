# project

This project is licensed under [Apache License 2.0](./LICENSE-Apache-2.0), see [NOTICE](./NOTICE).

## Direct dependencies

- [Flask](https://github.com/pallets/flask) - licensed under [BSD 3-Clause license](./LICENSE-BSD-3-Clause-flask)
- [pyjwt[crypto]](https://github.com/jpadilla/pyjwt) - licensed under [MIT License](./LICENSE-MIT-pyjwt)
- [realerikrani-sopenqlite](https://github.com/realerikrani/sopenqlite) - licensed under [Apache License 2.0](./LICENSE-Apache-2.0)
- [realerikrani-flaskapierr](https://github.com/realerikrani/flaskapierr) - licensed under [Apache License 2.0](./LICENSE-Apache-2.0)
- [realerikrani-base64token](https://github.com/realerikrani/base64token) - licensed under [Apache License 2.0](./LICENSE-Apache-2.0)

## What's it about

Add private and public key based project management API endpoints to your flask app.

See the docs folder in the GitHub repository for specific info about endpoints.

Set the location where the SQLite database `PROJECT_DATABASE_PATH` would be created.

```bash
export PROJECT_DATABASE_PATH=/path/to/your/db.sqlite
```

Register the project and public-key endpoints on a Flask application:

```python
from flask import Flask
from realerikrani.project import register_project

app = register_project(Flask(__name__))
```

To also register the trusted system endpoints under `/system`, set
`CREDENTIALS_DIRECTORY` to a directory containing the `system-key` file and use
`register_project_with_trusted_system_endpoints`:

```bash
export CREDENTIALS_DIRECTORY=/path/to/credentials
```

```python
from flask import Flask
from realerikrani.project import register_project_with_trusted_system_endpoints

app = register_project_with_trusted_system_endpoints(Flask(__name__))
```

Both registration functions are exported by the package's public interface.

## Migrating an existing database from version 1.* to 2.* project app

The `created_at_us` column was added to the `project` table. This is a
backward-incompatible database schema change for existing database files:
`CREATE TABLE IF NOT EXISTS` does not add columns to a table that already
exists, and the current application expects this column to be present. New,
empty databases are initialized with the column automatically.

Before upgrading an existing database:

1. Stop the application so it cannot write to the database during the
   migration.
2. Make sure `PROJECT_DATABASE_PATH` points to the database you intend to
   migrate, then create a backup:

   ```bash
   sqlite3 "$PROJECT_DATABASE_PATH" ".backup 'project-before-created-at-us.sqlite'"
   ```

3. Check whether the migration is needed. In the output, look for a row named
   `created_at_us`:

   ```bash
   sqlite3 "$PROJECT_DATABASE_PATH" "PRAGMA table_info(project);"
   ```

   If the column is already present, skip to step 4. Otherwise, run this
   migration once:

   ```bash
   sqlite3 -bail "$PROJECT_DATABASE_PATH" <<'SQL'
   BEGIN IMMEDIATE;
   ALTER TABLE project ADD COLUMN created_at_us INTEGER NOT NULL DEFAULT 0;
   UPDATE project
   SET created_at_us = COALESCE(
       (
           SELECT CAST(MIN(created_at) * 1000000 AS INTEGER)
           FROM public_key
           WHERE public_key.project_id = project.id
       ),
       0
   );
   CREATE INDEX IF NOT EXISTS project_page_idx
   ON project(created_at_us DESC, id DESC);
   COMMIT;
   SQL
   ```

   The earliest retained key timestamp is used as the best available
   project-creation timestamp. If a project has no retained keys, its
   `created_at_us` is set to `0`; its original creation time cannot be
   recovered from the old schema.
4. Verify that the column exists and that the migration populated values:

   ```bash
   sqlite3 "$PROJECT_DATABASE_PATH" \
     "SELECT COUNT(*) AS projects, COUNT(created_at_us) AS projects_with_timestamp FROM project;"
   ```

   The two counts should match. You can also inspect the migrated values with
   `SELECT id, name, created_at_us FROM project ORDER BY created_at_us DESC LIMIT 10;`.
5. Start the application again.
