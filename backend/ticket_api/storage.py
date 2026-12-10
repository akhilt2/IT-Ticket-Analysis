import copy
import json
import re
import threading
from datetime import datetime
from pathlib import Path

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
    return json.loads((root / 'sources.json').read_text())


class MemoryStore:
    """Explicit disposable demo/test repository. Never selected implicitly in hosted mode."""
    kind = 'memory-demo'

    def __init__(self, sources=None):
        self.sources = demo_sources() if sources is None else sources
        self.classification_budgets = {}
        self.lock = threading.RLock()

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
