from datetime import datetime

from .storage import tokens


POLICY_VERSION = 'supplied-dataset-v1'


def priority(impact, urgency):
    if not impact or not urgency:
        return None
    matrix = {'high': ['P1', 'P2', 'P3'], 'medium': ['P2', 'P3', 'P4'], 'low': ['P3', 'P4', 'P4']}
    return matrix[impact][['high', 'medium', 'low'].index(urgency)]


def diagnostic_confirmed(source, ticket, query):
    answer = ticket.get('diagnostic_answers', {}).get(source['id'])
    if answer is not None:
        return answer == 'yes'
    clue = source.get('diagnostic_clue', '').casefold().strip().rstrip('.')
    if not clue:
        return not source.get('diagnostic_question')
    position = query.casefold().find(clue)
    if position < 0:
        return False
    # Explicit denial/uncertainty must not accidentally confirm a quoted clue.
    prefix = query[max(0, position - 50):position].casefold()
    return not any(word in prefix.split() for word in ('not', 'never', 'whether', 'unsure', 'deny', 'false'))


class Analyzer:
    def __init__(self, store, provider=None):
        self.store, self.provider = store, provider

    def analyze(self, ticket, filters, now):
        query = ticket.get('title', '') + ' ' + ticket['description']
        effective = dict(filters)
        for field in ('application', 'environment'):
            if ticket.get(field):
                effective[field] = ticket[field]
        cutoff = min(now, datetime.fromisoformat(ticket['created_at'])) if ticket.get('created_at') else now
        embedding, retrieval_mode = None, 'lexical'
        if self.provider and hasattr(self.provider, 'embed'):
            try:
                embedding = self.provider.embed(query)
            except Exception:
                retrieval_mode = 'lexical (embedding unavailable)'
        hits = self.store.search(query, effective, cutoff, embedding=embedding)
        if embedding and self.store.kind == 'postgres':
            retrieval_mode = 'hybrid' if any(h.get('semantic_match') for h in hits) else 'lexical (no semantic matches)'
        candidates = [h for h in hits if h.get('reviewed') and h.get('steps') and
                      (h['source_type'] == 'kb' or h.get('status') == 'resolved') and
                      tokens(query) & tokens(h['title'] + ' ' + h['text']) and
                      (not h.get('required_terms') or set(h['required_terms']) & tokens(query))]
        questions, diagnostics, eligible, warnings = [], [], [], []
        for source in candidates:
            versions = source.get('applicable_versions', [])
            if versions and ticket.get('application_version') not in versions:
                questions.append(f"Confirm application version. {source['id']} supports only {', '.join(versions)}.")
                continue
            if not diagnostic_confirmed(source, ticket, query):
                question = source.get('diagnostic_question', 'Confirm the source applies to this incident.')
                diagnostics.append({'source_id': source['id'], 'question': question})
                questions.append(question)
                continue
            if source.get('required_permissions') == 'Service owner' or source.get('risk_level') == 'Medium':
                warnings.append(f"{source['id']} requires service-owner review; escalate to {source['assignment_group']}.")
                continue
            eligible.append(source)
        for source in hits:
            if source['source_type'] == 'ticket' and source.get('resolution_success') is False:
                warnings.append(f"{source['id']} records an unsuccessful prior attempt; it is not a verified fix.")
            if source.get('resolution_category') == 'Workaround':
                warnings.append(f"{source['id']} records temporary relief, not a durable resolution.")
        # Taxonomy suggestions can use history even when no article is safe to recommend.
        classification_sources = [h for h in hits if h['source_type'] == 'ticket' or h.get('reviewed')]
        category, subcategory = ('unknown', 'unknown')
        if classification_sources:
            best = max(classification_sources, key=lambda h: h['score'])
            category, subcategory = best['category'], best['subcategory']
        fallback = [{'source_id': h['id'], 'step_indexes': list(range(len(h['steps'])))} for h in eligible[:2]]
        proposals = fallback
        provider_name, model = 'extractive', None
        model_confidence, insufficient, unavailable = None, not bool(eligible), False
        if self.provider:
            try:
                result, provider_name, model = self.provider.generate(ticket, eligible)
                if not isinstance(result, dict) or not isinstance(result.get('recommendations'), list):
                    raise ValueError('Invalid provider response')
                insufficient = bool(result.get('insufficient_evidence', False)) or insufficient
                proposals = result['recommendations']
                taxonomy = {(h['category'], h['subcategory']) for h in classification_sources}
                label = (result.get('category'), result.get('subcategory'))
                if label in taxonomy:
                    category, subcategory = label
                score = result.get('confidence')
                if isinstance(score, (int, float)) and not isinstance(score, bool) and 0 <= score <= 1:
                    model_confidence = score
                    insufficient = insufficient or score < 0.6
            except Exception:
                provider_name, unavailable, proposals = 'extractive (provider unavailable)', True, fallback
        paths, used = [], set()
        by_id = {h['id']: h for h in eligible}
        if not insufficient and ticket.get('environment') and ticket.get('application'):
            for proposal in proposals[:3]:
                if not isinstance(proposal, dict) or not isinstance(proposal.get('source_id'), str):
                    continue
                source = by_id.get(proposal['source_id'])
                if not source or source['id'] in used:
                    continue
                indexes = proposal.get('step_indexes', [])
                if not isinstance(indexes, list) or not indexes or any(type(i) is not int or i < 0 or i >= len(source['steps']) for i in indexes):
                    continue
                # Preserve the entire approved sequence: a model cannot omit prerequisites.
                if set(indexes) != set(range(len(source['steps']))):
                    continue
                used.add(source['id'])
                steps = [{'text': text, 'evidence': [{'source_id': source['id'], 'source_version': source['version'],
                          'excerpt': text, 'step_index': index}]} for index, text in enumerate(source['steps'])]
                paths.append({'id': f'path-{source["id"]}', 'title': source['title'], 'steps': steps,
                              'verification': source.get('verification', 'Verify the reported symptom is resolved.'),
                              'requires_human_review': True})
        if not ticket.get('environment'):
            questions.append('Which environment is affected?')
        if not ticket.get('application'):
            questions.append('Which application or service is affected?')
        if not ticket.get('impact') or not ticket.get('urgency'):
            questions.append('Confirm business impact and urgency before assigning priority.')
        if not paths:
            questions.append('Provide the exact symptom, error code, and steps already attempted; route to the support owner if unresolved.')
        return {'classification': {'category': category, 'subcategory': subcategory,
                    'priority': priority(ticket.get('impact'), ticket.get('urgency')),
                    'confidence': model_confidence, 'confidence_kind': 'uncalibrated model self-report' if model_confidence is not None else 'not available',
                    'evidence_strength': 'limited' if eligible else 'none',
                    'basis': 'Retrieved source taxonomy; priority uses the impact/urgency matrix.'},
                'ticket_matches': [h for h in hits if h['source_type'] == 'ticket'],
                'kb_matches': [h for h in hits if h['source_type'] == 'kb'],
                'resolution_paths': paths, 'questions': list(dict.fromkeys(questions)),
                'diagnostics': diagnostics, 'warnings': warnings,
                'disposition': 'review' if paths else ('escalate' if warnings and not diagnostics else 'clarify'),
                'filters': effective, 'evidence_as_of': cutoff.isoformat(), 'policy_version': POLICY_VERSION,
                'retrieval_mode': retrieval_mode, 'provider': provider_name, 'model': model,
                'degraded': unavailable or not self.provider,
                'notice': 'Synthetic demo evidence. Suggestions require analyst review; no actions are executed.'}
