"""Load only the versioned, redacted synthetic demo sources. --embed opts into API charges."""
import argparse
import json
import os

import psycopg
from psycopg.types.json import Jsonb

from backend.ticket_api.privacy import clean
from backend.ticket_api.storage import demo_sources


def seed(url, embed=False):
    provider = None
    if embed:
        from backend.ticket_api.provider import OpenAIProvider
        os.environ['ENABLE_EMBEDDINGS'] = 'true'
        provider = OpenAIProvider()
    with psycopg.connect(url) as connection:
        for source in demo_sources():
            source = clean(source)
            vector = provider.embed(source['title'] + ' ' + source['text']) if provider else None
            connection.execute('''INSERT INTO evidence_sources(id,payload,embedding,embedding_model) VALUES (%s,%s,%s::vector,%s)
                ON CONFLICT(id) DO UPDATE SET payload=EXCLUDED.payload,
                embedding=CASE WHEN EXCLUDED.embedding IS NOT NULL THEN EXCLUDED.embedding
                    WHEN evidence_sources.payload->>'text'=EXCLUDED.payload->>'text' AND evidence_sources.payload->>'title'=EXCLUDED.payload->>'title'
                    THEN evidence_sources.embedding ELSE NULL END,
                embedding_model=CASE WHEN EXCLUDED.embedding IS NOT NULL THEN EXCLUDED.embedding_model
                    WHEN evidence_sources.payload->>'text'=EXCLUDED.payload->>'text' AND evidence_sources.payload->>'title'=EXCLUDED.payload->>'title'
                    THEN evidence_sources.embedding_model ELSE NULL END''',
                (source['id'], Jsonb(source), json.dumps(vector) if vector else None, provider.embedding_model if provider else None))
    print(f'Loaded {len(demo_sources())} synthetic sources; embeddings={embed}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--embed', action='store_true')
    args = parser.parse_args()
    seed(os.environ['DATABASE_URL'], args.embed)
