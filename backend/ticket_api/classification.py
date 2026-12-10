"""Hybrid classification with explicit provenance, temporal boundaries and abstention."""
import hashlib
import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from .baseline import TextBaseline
from .privacy import clean

DATA = Path(__file__).parents[1] / 'data'
VERSION = 'hybrid-classification-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


@lru_cache(maxsize=1)
def load_taxonomy():
    return json.loads((DATA / 'taxonomy.json').read_text())


def valid_label(category, subcategory):
    return any(r['category'] == category and r['subcategory'] == subcategory for r in load_taxonomy()['labels'])


class ModelDecision(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    category: str = Field(max_length=100)
    subcategory: str = Field(max_length=100)
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str] = Field(max_length=5)
    ticket_excerpt: str = Field(max_length=500)
    needs_clarification: bool
    missing_information: list[str] = Field(max_length=3)
    explanation: str = Field(max_length=500)


class BudgetExceeded(Exception):
    pass


@lru_cache(maxsize=16)
def fit_rows(serialized):
    return TextBaseline().fit(json.loads(serialized))


class HybridClassifier:
    def __init__(self, store, policy=None, mode='hybrid'):
        if mode not in ('hybrid', 'local', 'openai'):
            raise ValueError('Unknown classification mode')
        self.mode = mode
        self.store = store
        self.taxonomy = load_taxonomy()
        self.taxonomy_sha256 = digest(self.taxonomy)
        policy_path = DATA / 'classification_policy.json'
        self.policy = policy if policy is not None else (json.loads(policy_path.read_text()) if policy_path.exists() else {})

    def local(self, ticket, cutoff):
        rows = [{'id': s['id'], 'title': s['title'], 'description': s['text'],
                 'category': s['category'], 'subcategory': s['subcategory']}
                for s in self.store.training_sources(cutoff) if valid_label(s['category'], s['subcategory'])]
        rows.sort(key=lambda r: r['id'])
        serialized = json.dumps(rows, sort_keys=True)
        training_sha = hashlib.sha256(serialized.encode()).hexdigest()
        scores = fit_rows(serialized).predict_scores(ticket.get('title', '') + ' ' + ticket['description'])
        return {'scores': scores, 'training_sha256': training_sha, 'training_rows': len(rows)}

    def calibrated(self, local, cutoff):
        policy = self.policy
        if (policy.get('version', VERSION) != VERSION or
                policy.get('training_sha256') != local['training_sha256'] or
                policy.get('taxonomy_sha256') != self.taxonomy_sha256 or
                not policy.get('calibration_available_at') or
                datetime.fromisoformat(policy['calibration_available_at']) > cutoff):
            return None
        raw = local['scores'][0]['probability']
        for bucket in policy.get('bins', []):
            if bucket['lower'] <= raw < bucket['upper'] and bucket['count'] >= 20:
                # Smoothed empirical accuracy within a validation bin; not a guarantee for this ticket.
                return (bucket['correct'] + 1) / (bucket['count'] + 2)
        return None

    def classify(self, ticket, hits, cutoff, provider=None):
        ticket = clean(ticket)
        local = self.local(ticket, cutoff)
        top = local['scores'][0] if local['scores'] else None
        sources = [h for h in hits if (h['source_type'] == 'ticket' or h.get('reviewed'))
                   and valid_label(h['category'], h['subcategory'])]
        sources.sort(key=lambda h: (-h['score'], h['id']))
        label = (top['category'], top['subcategory']) if top else ('unknown', 'unknown')
        # Preserve a useful evidence-based suggestion when the local model lacks vocabulary/history.
        if top is None and sources:
            label = (sources[0]['category'], sources[0]['subcategory'])
        evidence_ids = [h['id'] for h in sources if (h['category'], h['subcategory']) == label][:5]
        supported = bool(sources) and (sources[0]['category'], sources[0]['subcategory']) == label
        calibrated = self.calibrated(local, cutoff) if top else None
        threshold = self.policy.get('threshold')
        confident = calibrated is not None and threshold is not None and top['probability'] >= threshold
        reason = 'supported_local' if confident and supported else (
            'evidence_disagreement' if top and sources and not supported else
            'no_supporting_evidence' if not supported else 'uncalibrated_or_uncertain')
        result = dict(category=label[0], subcategory=label[1],
                      confidence=calibrated if calibrated is not None else (top['probability'] if top else None),
                      confidence_kind='validation-bin estimate (synthetic)' if calibrated is not None else
                          ('uncalibrated local probability' if top else 'not available'),
                      raw_local_probability=top['probability'] if top else None,
                      route='local' if top else 'retrieval', routing_reason=reason,
                      requires_review=not (confident and supported),
                      evidence_strength='supported' if supported else 'limited',
                      evidence_ids=evidence_ids, ticket_excerpt='', missing_information=[],
                      basis='Historical text classifier with retrieved evidence; priority uses impact and urgency.',
                      model='multinomial-naive-bayes' if top else None, usage=None,
                      policy_version=VERSION, taxonomy_version=self.taxonomy['version'],
                      training_sha256=local['training_sha256'], training_rows=local['training_rows'],
                      calibration_sha256=digest(self.policy) if calibrated is not None else None)
        result['mode'] = self.mode
        if not result['requires_review'] and self.mode != 'openai':
            return result
        if self.mode == 'local' or provider is None or not getattr(provider, 'classification_enabled', hasattr(provider, 'classify')):
            result['routing_reason'] += ':openai_disabled'
            return result
        result['requires_review'] = True
        raw = None
        try:
            raw = provider.classify(ticket, sources[:5], self.taxonomy, self.store.reserve_classification_tokens)
            decision = ModelDecision.model_validate({k: v for k, v in raw.items() if k not in ('model', 'usage')})
            unknown = (decision.category, decision.subcategory) == ('unknown', 'unknown')
            if not unknown and not valid_label(decision.category, decision.subcategory):
                raise ValueError('Invalid taxonomy pair')
            by_id = {h['id']: h for h in sources[:5]}
            if any(ref not in by_id or (by_id[ref]['category'], by_id[ref]['subcategory']) !=
                   (decision.category, decision.subcategory) for ref in decision.evidence_ids):
                raise ValueError('Invalid evidence reference')
            text = ticket.get('title', '') + ' ' + ticket['description']
            if decision.ticket_excerpt and decision.ticket_excerpt not in text:
                raise ValueError('Excerpt not found in ticket')
            if not unknown and not decision.evidence_ids and not decision.ticket_excerpt:
                raise ValueError('Classification requires cited input or evidence')
            if unknown and not decision.needs_clarification:
                raise ValueError('Unknown classification requires clarification')
            result.update(category=decision.category, subcategory=decision.subcategory,
                          confidence=decision.confidence, confidence_kind='uncalibrated model self-report',
                          route='openai', model=raw['model'], usage=raw.get('usage'),
                          routing_reason=reason, requires_review=True,
                          evidence_ids=decision.evidence_ids, ticket_excerpt=decision.ticket_excerpt,
                          evidence_strength='limited', missing_information=decision.missing_information,
                          basis=decision.explanation, calibration_sha256=None)
            if decision.needs_clarification:
                result['routing_reason'] = 'needs_clarification'
            # An uncalibrated model cannot promote itself to accepted status.
            return clean(result)
        except BudgetExceeded:
            result['routing_reason'] = 'budget_exhausted'
        except (ValueError, TypeError, KeyError):
            result['routing_reason'] = 'provider_invalid_response'
        except Exception:
            result['routing_reason'] = 'provider_unavailable'
        if isinstance(raw, dict):
            result['usage'] = raw.get('usage')
        return result
