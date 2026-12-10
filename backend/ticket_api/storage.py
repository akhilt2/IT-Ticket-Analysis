import copy
import hashlib
import json
import re
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

TABLES = {'sessions', 'tickets', 'analyses', 'feedback', 'outcomes'}
STOPWORDS = {'the', 'a', 'an', 'is', 'to', 'and', 'of', 'with', 'for', 'my', 'i', 'in', 'it', 'on', 'can', 'cannot', 'not', 'error', 'issue'}


def tokens(text):
    return set(re.findall(r'[a-z0-9]+', text.lower())) - STOPWORDS


def eligible(source, filters, now):
    if source.get('visibility') != 'demo' or datetime.fromisoformat(source['available_at']) > now:
        return False
    for key in ('application', 'category', 'environment', 'status', 'assignment_group'):
        if key == 'status' and source.get('source_type') == 'kb':
            continue
        if key == 'environment' and source.get('source_type') == 'kb' and source.get(key) == '*':
            continue
        if filters.get(key) and source.get(key, '').casefold() != filters[key].casefold():
            return False
    created = source['created_at'][:10]
    return not ((filters.get('date_from') and created < str(filters['date_from'])) or
                (filters.get('date_to') and created > str(filters['date_to'])))


def ranked(source, score, query):
    overlap = sorted(tokens(query) & tokens(source['title'] + ' ' + source['text']))
    codes = lambda text: set(re.findall(r'\b[A-Z]{2,8}-\d{2,6}\b', text.upper()))
    possible_duplicate = source['source_type'] == 'ticket' and bool(codes(query) & codes(source['text']))
    return copy.deepcopy(source) | {'score': round(float(score), 6), 'relation': 'possible_duplicate' if possible_duplicate else 'related_candidate',
                                   'duplicate_basis': 'Shared error code; incident identity must be confirmed by an analyst.' if possible_duplicate else None,
                                   'relevance_reason': 'Shared terms: ' + ', '.join(overlap) if overlap else 'Semantic similarity; verify applicability.'}


def demo_sources():
    root = Path(__file__).parents[1] / 'data'
    supplied = root / 'supplied' / 'sources.json'
    return json.loads((supplied if supplied.exists() else root / 'sources.json').read_text())


class Conflict(Exception):
    pass


class MemoryStore:
    """Explicit disposable demo/test repository. Never selected implicitly in hosted mode."""
    kind = 'memory-demo'

    def __init__(self, sources=None):
        self.rows = {table: {} for table in TABLES}
        self.sources = demo_sources() if sources is None else sources
        self.responses = {}
        self.classification_budgets = {}
        self.lock = threading.RLock()

    def save(self, table, row):
        with self.lock:
            self.rows[table][row['id']] = copy.deepcopy(row)
        return row

    def ready(self):
        return bool(self.sources)

    def training_sources(self, now):
        return [copy.deepcopy(s) for s in self.sources if s['source_type'] == 'ticket'
                and s.get('status', '').lower() == 'resolved' and eligible(s, {}, now)]

    def reserve_classification_tokens(self, day, amount, limit):
        with self.lock:
            used = self.classification_budgets.get(day, 0)
            if amount <= 0 or used + amount > limit:
                return False
            self.classification_budgets[day] = used + amount
            return True

    def get(self, table, row_id):
        with self.lock:
            return copy.deepcopy(self.rows[table].get(row_id))

    def list(self, table, session_id):
        with self.lock:
            return copy.deepcopy([r for r in self.rows[table].values() if r.get('session_id') == session_id])

    def atomic(self, scope, key, payload, action):
        fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        with self.lock:
            previous = self.responses.get((scope, key))
            if previous:
                if previous[0] != fingerprint:
                    raise Conflict('Idempotency key was already used with different input')
                return copy.deepcopy(previous[1])
            snapshot = copy.deepcopy(self.rows)
            try:
                result = action()
            except Exception:
                self.rows = snapshot
                raise
            self.responses[(scope, key)] = (fingerprint, copy.deepcopy(result))
            return result

    def search(self, query, filters, now, embedding=None):
        query_tokens = tokens(query)
        hits = []
        for source in self.sources:
            if not eligible(source, filters, now):
                continue
            overlap = query_tokens & tokens(source['title'] + ' ' + source['text'])
            if overlap:
                hits.append(ranked(source, len(overlap) / max(len(query_tokens), 1), query))
        ordered = sorted(hits, key=lambda h: (-h['score'], h['id']))
        return [h for kind in ('kb', 'ticket') for h in [r for r in ordered if r['source_type'] == kind][:5]]


class PostgresStore:
    kind = 'postgres'

    def __init__(self, url):
        from psycopg_pool import ConnectionPool
        self.url = url
        self.pool = ConnectionPool(url, min_size=1, max_size=5, timeout=10, open=True, kwargs={'autocommit': True})
        self.local = threading.local()

    @contextmanager
    def connection(self):
        current = getattr(self.local, 'connection', None)
        if current is not None:
            yield current
        else:
            with self.pool.connection() as connection:
                yield connection

    def save(self, table, row):
        from psycopg import sql
        from psycopg.types.json import Jsonb
        assert table in TABLES
        with self.connection() as conn:
            conn.execute(sql.SQL('INSERT INTO {} (id, session_id, payload) VALUES (%s,%s,%s) '
                                 'ON CONFLICT (id) DO UPDATE SET payload=EXCLUDED.payload').format(sql.Identifier(table)),
                         (row['id'], row.get('session_id', row['id']), Jsonb(row)))
        return row

    def ready(self):
        with self.connection() as conn:
            return bool(conn.execute('SELECT EXISTS(SELECT 1 FROM evidence_sources)').fetchone()[0])

    def training_sources(self, now):
        with self.connection() as conn:
            rows = conn.execute("SELECT payload FROM evidence_sources WHERE payload->>'visibility'='demo' "
                                "AND payload->>'source_type'='ticket' AND lower(payload->>'status')='resolved' "
                                "AND (payload->>'available_at')::timestamptz <= %s ORDER BY id", (now,)).fetchall()
        return [row[0] for row in rows]

    def reserve_classification_tokens(self, day, amount, limit):
        if amount <= 0 or amount > limit:
            return False
        # Separate committed connection: a later analysis rollback cannot refund an API attempt.
        import psycopg
        with psycopg.connect(self.url, autocommit=True, connect_timeout=5) as conn:
            row = conn.execute('INSERT INTO classification_budgets(day,reserved_tokens) VALUES (%s,%s) '
                               'ON CONFLICT(day) DO UPDATE SET reserved_tokens=classification_budgets.reserved_tokens+EXCLUDED.reserved_tokens '
                               'WHERE classification_budgets.reserved_tokens+EXCLUDED.reserved_tokens<=%s RETURNING reserved_tokens',
                               (day, amount, limit)).fetchone()
        return row is not None

    def get(self, table, row_id):
        from psycopg import sql
        assert table in TABLES
        with self.connection() as conn:
            row = conn.execute(sql.SQL('SELECT payload FROM {} WHERE id=%s').format(sql.Identifier(table)), (row_id,)).fetchone()
        return row[0] if row else None

    def list(self, table, session_id):
        from psycopg import sql
        assert table in TABLES
        with self.connection() as conn:
            rows = conn.execute(sql.SQL('SELECT payload FROM {} WHERE session_id=%s ORDER BY id').format(sql.Identifier(table)), (session_id,)).fetchall()
        return [row[0] for row in rows]

    def atomic(self, scope, key, payload, action):
        from psycopg.types.json import Jsonb
        fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        with self.pool.connection() as conn, conn.transaction():
            self.local.connection = conn
            try:
                # Serialize all writes in a session, including lifecycle transitions.
                conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (scope,))
                previous = conn.execute('SELECT fingerprint,response FROM idempotency WHERE scope=%s AND key=%s', (scope, key)).fetchone()
                if previous:
                    if previous[0] != fingerprint:
                        raise Conflict('Idempotency key was already used with different input')
                    return previous[1]
                result = action()
                conn.execute('INSERT INTO idempotency(scope,key,fingerprint,response) VALUES (%s,%s,%s,%s)',
                             (scope, key, fingerprint, Jsonb(result)))
                return result
            finally:
                self.local.connection = None

    def search(self, query, filters, now, embedding=None):
        # Restrict visibility and metadata BEFORE ranking, including the vector branch.
        predicates = ["payload->>'visibility'='demo'", "(payload->>'available_at')::timestamptz <= %s"]
        params = [now]
        for key in ('application', 'category', 'environment', 'status', 'assignment_group'):
            if filters.get(key):
                predicate = f"lower(payload->>'{key}')=lower(%s)"
                if key == 'environment':
                    predicate = f"({predicate} OR (payload->>'source_type'='kb' AND payload->>'environment'='*'))"
                if key == 'status':
                    predicate = f"({predicate} OR payload->>'source_type'='kb')"
                predicates.append(predicate)
                params.append(filters[key])
        for key, op in [('date_from', '>='), ('date_to', '<=')]:
            if filters.get(key):
                predicates.append(f"(payload->>'created_at')::date {op} %s::date")
                params.append(str(filters[key]))
        vector = json.dumps(embedding) if embedding else None
        query_sql = '''WITH allowed AS (
          SELECT *, ts_rank_cd(search_text, to_tsquery('english', %s)) AS lexical,
            CASE WHEN %s::vector IS NULL THEN NULL ELSE 1-(embedding <=> %s::vector) END AS semantic
          FROM evidence_sources WHERE ''' + ' AND '.join(predicates) + '''
        ), lexical AS (
          SELECT id, row_number() OVER (PARTITION BY payload->>'source_type' ORDER BY lexical DESC,id) AS rank FROM allowed WHERE lexical>0
        ), semantic AS (
          SELECT id, row_number() OVER (PARTITION BY payload->>'source_type' ORDER BY semantic DESC,id) AS rank FROM allowed WHERE semantic>0.55
        ), scored AS (SELECT a.payload, a.id, s.id IS NOT NULL AS semantic_match, COALESCE(1.0/(60+l.rank),0)+COALESCE(1.0/(60+s.rank),0) AS score
          FROM allowed a LEFT JOIN lexical l USING(id) LEFT JOIN semantic s USING(id)
          WHERE l.id IS NOT NULL OR s.id IS NOT NULL), grouped AS (
          SELECT *, row_number() OVER (PARTITION BY payload->>'source_type' ORDER BY score DESC,id) AS group_rank FROM scored
        ) SELECT payload,score,semantic_match FROM grouped WHERE group_rank<=5 ORDER BY score DESC,id'''
        with self.connection() as conn:
            lexical_query = ' | '.join(sorted(tokens(query)))
            rows = conn.execute(query_sql, [lexical_query, vector, vector, *params]).fetchall()
        return [ranked(row[0], row[1], query) | {'semantic_match': row[2]} for row in rows]
