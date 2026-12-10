"""Apply ordered SQL migrations atomically with a checksum ledger."""
import hashlib
import os
from pathlib import Path

import psycopg


def migrate(url):
    with psycopg.connect(url) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(7214891001)')
        connection.execute('CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())')
        for path in sorted((Path(__file__).parents[2] / 'db/migrations').glob('*.sql')):
            content = path.read_text()
            digest = hashlib.sha256(content.encode()).hexdigest()
            existing = connection.execute('SELECT checksum FROM schema_migrations WHERE name=%s', (path.name,)).fetchone()
            if existing:
                if existing[0] != digest:
                    raise RuntimeError(f'Applied migration changed: {path.name}; create a new migration instead')
                continue
            connection.execute(content)
            connection.execute('INSERT INTO schema_migrations(name,checksum) VALUES (%s,%s)', (path.name,digest))
            print('Applied', path.name)


if __name__ == '__main__':
    migrate(os.environ['DATABASE_URL'])
