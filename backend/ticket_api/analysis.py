from .storage import tokens


def priority(impact, urgency):
    if not impact or not urgency:
        return None
    return {'high': ['P1', 'P2', 'P3'], 'medium': ['P2', 'P3', 'P4'], 'low': ['P3', 'P4', 'P4']}[impact][['high', 'medium', 'low'].index(urgency)]


class Analyzer:
    def __init__(self, store, provider=None):
        self.store, self.provider = store, provider

    def analyze(self, ticket, filters, now):
        query = ticket.get('title', '') + ' ' + ticket['description']
        # The incident's known environment/application cannot be overridden by search controls.
        effective = dict(filters)
        for field in ('application', 'environment'):
            if ticket.get(field):
                effective[field] = ticket[field]
        embedding, retrieval_mode = None, 'lexical'
        if self.provider and hasattr(self.provider, 'embed'):
            try:
                embedding = self.provider.embed(query)
                if embedding:
                    retrieval_mode = 'hybrid' if self.store.kind == 'postgres' else 'lexical'
            except Exception:
                retrieval_mode = 'lexical (embedding unavailable)'
        hits = self.store.search(query, effective, now, embedding=embedding)
        eligible = [h for h in hits if h.get('reviewed') and h.get('steps') and
                    (h['source_type'] == 'kb' or h.get('status') == 'resolved') and
                    tokens(query) & tokens(h['title'] + ' ' + h['text']) and
                    (not h.get('required_terms') or set(h['required_terms']) & tokens(query))]
        category, subcategory = ('unknown', 'unknown')
        # Classification is a transparent retrieval suggestion, never a calibrated probability.
        if eligible:
            category, subcategory = eligible[0]['category'], eligible[0]['subcategory']
        proposals = [{'source_id': h['id'], 'step_indexes': list(range(len(h['steps'])))} for h in eligible[:2]]
        provider_name, model = 'extractive', None
        model_confidence, insufficient, unavailable = None, not bool(eligible), False
        if self.provider:
            try:
                result, provider_name, model = self.provider.generate(ticket, eligible)
                if not isinstance(result, dict) or not isinstance(result.get('recommendations'), list):
                    raise ValueError('Invalid provider response')
                insufficient = bool(result.get('insufficient_evidence', False)) or insufficient
                proposals = result['recommendations']
                taxonomy = {(h['category'], h['subcategory']) for h in eligible}
                label = (result.get('category'), result.get('subcategory'))
                if label in taxonomy:
                    category, subcategory = label
                score = result.get('confidence')
                if isinstance(score, (int, float)) and not isinstance(score, bool) and 0 <= score <= 1:
                    model_confidence = score
                    insufficient = insufficient or score < 0.6
            except Exception:
                # Surface provider failures; reviewed extractive evidence remains usable.
                provider_name, unavailable = 'extractive (provider unavailable)', True
        paths, used = [], set()
        by_id = {h['id']: h for h in eligible}
        if not insufficient and ticket.get('environment') and ticket.get('application'):
            for proposal in proposals[:3]:
                if not isinstance(proposal, dict):
                    continue
                source = by_id.get(proposal.get('source_id'))
                if not source or source['id'] in used:
                    continue
                indexes = proposal.get('step_indexes', [])
                if not isinstance(indexes, list) or not indexes or any(type(i) is not int or i < 0 or i >= len(source['steps']) for i in indexes):
                    continue
                used.add(source['id'])
                steps = [{'text': source['steps'][i], 'evidence': [{'source_id': source['id'],
                          'source_version': source['version'], 'excerpt': source['steps'][i],
                          'step_index': i}]} for i in sorted(set(indexes))]
                paths.append({'id': f'path-{source["id"]}', 'title': source['title'], 'steps': steps,
                              'verification': source.get('verification', 'Verify the reported symptom is resolved.'),
                              'requires_human_review': True})
        questions = []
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
                    'basis': 'Retrieved reviewed source taxonomy; priority uses the impact/urgency matrix.'},
                'ticket_matches': [h for h in hits if h['source_type'] == 'ticket'],
                'kb_matches': [h for h in hits if h['source_type'] == 'kb'],
                'resolution_paths': paths, 'questions': questions,
                'disposition': 'review' if paths else 'clarify', 'filters': effective,
                'retrieval_mode': retrieval_mode, 'provider': provider_name, 'model': model,
                'degraded': unavailable or not self.provider,
                'notice': 'Synthetic demo evidence. Suggestions require analyst review; no actions are executed.'}
