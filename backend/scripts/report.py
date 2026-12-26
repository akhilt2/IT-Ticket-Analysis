"""Render the archived v1 evaluation and examples from their matching inputs."""
import csv
import io
import json
from zipfile import ZipFile
from pathlib import Path


ROOT=Path(__file__).parents[2]


def render():
    reports={name:json.loads((ROOT/f'eval/hosted/{name}.json').read_text()) for name in ('validation','test','validation-postgres','test-postgres')}
    lines=['# Evaluation report','', 'Measured locally on the supplied synthetic dataset. No live OpenAI/embedding calls or hosted performance tests were performed.', '',
           'The fixed policy is validated before test scoring; its code-and-corpus checksum is stored in every report. Scores below are for Normal-access inputs only. Restricted inputs are excluded rather than exposing their evidence.', '',
           '| Mode / split | Scored queries | Subcategory macro-F1 | Naive Bayes macro-F1 | Priority accuracy | Duplicate Recall@5 | Root-cause Recall@5 | Abstention |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name,r in reports.items():
        lines.append(f"| {name} | {r['evaluated_normal_rows']} | {r['subcategory_macro_f1']:.3f} | {r['baseline_macro_f1']:.3f} | {r['priority_accuracy']:.3f} | {r['duplicate']['recall_at_5']:.3f} | {r['root_cause_similarity']['recall_at_5']:.3f} | {r['recommendation_abstention_rate']:.3f} |")
    test=reports['test-postgres']
    lines += ['', '## What was measured', '',
        '- Training: only Normal, Historical, Resolved records. Fitting at each query time excludes future-resolved history. Local confidence uses 57 later validation labels and is unavailable before the final calibration timestamp. Test labels and reviewer keys never enter prediction.',
        '- Retrieval: strict duplicate relevance uses the supplied nonempty duplicate group; broader similarity uses root-cause identity. Both require authorized history available at intake and matching application/environment.',
        f"- PostgreSQL test duplicate metrics cover {test['duplicate']['queries_with_eligible_positives']} queries with positives; {test['duplicate']['queries_without_eligible_positives']} have no eligible positive. Recall@5 is retrieved positives divided by all eligible positives; it is not Hit@5.",
        f"- PostgreSQL test duplicate Hit@5: {test['duplicate']['hit_at_5']:.3f}; MRR@5: {test['duplicate']['mrr_at_5']:.3f}. Root-cause similarity has {test['root_cause_similarity']['queries_with_eligible_positives']} queries with positives and {test['root_cause_similarity']['queries_without_eligible_positives']} without.",
        '- Every emitted step in these runs has an exact source excerpt (citation rate 1.000). This checks traceability, not operational usefulness.',
        '- PostgreSQL full-text and memory token matching are different baselines. Their results are reported separately. The optional vector SQL path is integration-tested with a synthetic unit vector; this is not an embedding-quality evaluation.',
        '- Validation excludes 5 Restricted queries; test excludes 29. No restricted source is shown to the public-demo analyst.', '',
        '## PostgreSQL test scenario slices', '', '| Primary scenario | Queries | Recommendation abstention |', '| --- | ---: | ---: |']
    for case,values in test['case_slices'].items():
        lines.append(f"| {case} | {values['count']} | {values['abstention_rate']:.3f} |")
    lines += ['', '## Hybrid classification', '',
        'The classifier trains on 912 visible historical records when all history is available. A five-bin empirical confidence policy and a routing threshold are fitted using 57 Normal validation tickets created after the final historical resolution. Earlier tickets use only their available history and receive uncalibrated probabilities. The replay assumes validation labels were available by the final validation timestamp; their actual annotation timestamps are not supplied.', '',
        f"PostgreSQL test: category macro-F1 {test['category_macro_f1']:.3f}; subcategory macro-F1 {test['subcategory_macro_f1']:.3f}; classification review rate {test['classification_review_rate']:.1%}. Of {test['accepted_classifications']} locally supported predictions, {test['accepted_classification_errors']} were incorrect. This is a descriptive result on reused synthetic test data, not a prospective accuracy guarantee.", '',
        'OpenAI was disabled for these runs. Local and hybrid routing therefore share predictions; uncertain cases remain flagged for analyst review. Live OpenAI-only and hybrid comparisons require explicit paid evaluation and have not been measured. Confidence-bin statistics (separated by confidence type), error cases, routes and token usage are included in the JSON artifacts.', '',
        *[f"- Observed classification error: `{r['ticket_id']}` expected `{r['expected']}`, predicted `{r['predicted']}`." for r in test['classification_errors']], '',
        'Known-incident follow-ups intentionally share event identity with history; that slice is not a measure of generalization to new outages. The unseen-cause slice has only three Normal-access cases and is too small for broad claims.', '',
        '## Limitations and MTTR', '',
        'The inputs are templated and their application names strongly identify subcategories. High classification scores are not evidence of enterprise readiness. Diagnostic follow-up answers from the reviewer key are never silently supplied to the predictor. Some applicable scenarios still abstain when lexical retrieval or version evidence is insufficient.', '',
        'Live OpenAI accuracy, production confidence calibration, multilingual quality, external load and hosted latency remain unmeasured. A fresh independently labelled challenge set is still needed. No end-to-end latency claim is made from the local analysis timers. An analyst must judge usefulness and permissions before applying any step.', '',
        'Historical handling modes and timestamps are simulated and deliberately do not encode an AI speed benefit. Runtime MTTR uses separately verified events in each session, separates simulated from observed outcomes, and reports unresolved counts. A real counterbalanced analyst exercise is needed to estimate productivity savings.', '',
        'Reproduce with `python -m backend.scripts.evaluate --split validation`, then `--split test`. For the hosted retrieval implementation, set a seeded `DATABASE_URL` and add `--postgres` to both commands. The JSON files in `eval/hosted/` contain per-query results, denominator counts and policy checksums.']
    (ROOT/'docs/evaluation-report-v1.md').write_text('\n'.join(lines)+'\n')
    with ZipFile(ROOT/'data/archive/synthetic-v1.zip') as archive:
        with archive.open('test_inputs.csv') as raw:
            inputs = {row['ticket_id']: row for row in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig'))}
    records=test['records']
    examples=[next(r for r in records if r['case_type']=='routine' and not r['abstained']),
              next(r for r in records if r['case_type']=='clarification needed' and r['result']['diagnostics']),
              next(r for r in records if r['case_type']=='unseen cause')]
    lines=['# Worked examples','', 'These are actual outputs from the PostgreSQL lexical test run, using supplied intake fields and no live model. Source versions and snippets below come from stored run outputs. All tickets and outcomes are synthetic.']
    for index,record in enumerate(examples,1):
        source=inputs[record['ticket_id']];result=record['result'];classification=result['classification']
        lines += ['', f"## {index}. {record['case_type'].capitalize()} — {record['ticket_id']}", '',
                  f"**Input:** {source['title']}. {source['description']}", '',
                  f"**Context:** {source['application']} {source['application_version']}, {source['environment']}; intake {source['created_at']} UTC.", '',
                  f"**Actual result:** {classification['category']} / {classification['subcategory']}, {classification['priority']}; disposition `{result['disposition']}`. Classification confidence: {classification['confidence']} ({classification['confidence_kind']}); review required: {classification['requires_review']}.", '',
                  f"**Retrieved historical IDs:** {', '.join(record['retrieved_ticket_ids']) or 'none'}. These are candidates, not confirmed duplicates."]
        for path in result['resolution_paths']:
            lines += ['', f"**Path:** {path['title']}", '']
            for number,step in enumerate(path['steps'],1):
                citation=step['evidence'][0]
                lines.append(f"{number}. {step['text']} — `{citation['source_id']}` version `{citation['source_version']}`; the stored excerpt is exactly this step text.")
            lines += ['',f"**Verification required:** {path['verification']}"]
        if not result['resolution_paths']:
            lines += ['', '**No resolution path was emitted.**']
        if result['questions']:
            lines += ['', '**Questions returned:**', '', *['- '+q for q in result['questions']]]
        if result['warnings']:
            lines += ['', '**Warnings returned:**', '', *['- '+w for w in result['warnings']]]
        lines += ['', 'The run does not resolve the ticket. Feedback and a verified outcome are separate API events.']
    (ROOT/'docs/examples-v1.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    render()
