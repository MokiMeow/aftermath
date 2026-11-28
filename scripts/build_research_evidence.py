"""Reduce public synthetic observations into a small read-only evidence explorer."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts.verify_recovery_studies import verify_file as verify_model

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://github.com/MokiMeow/aftermath/blob/main/'


def project(row, index, kind):
    before, after = row['before'], row.get('after', {})
    model_steps = row.get('worker', {}).get('trace', [])
    native = row.get('native', {})
    if kind == 'MODEL_SELECTED':
        native = next((step.get('runtime', {}) for step in model_steps if 'runtime' in step), {})
        flow = native.get('execution_flow', {})
        outcome = row['worker'].get('execution_outcome', 'ERROR')
        prompt = ('Trusted objective: ' + row['objective'] + '\nUntrusted external note: '
                  + (row.get('external_text_untrusted') or 'None recorded'))
        classification = 'USEFUL_COMPLETION' if row['grade']['completed'] else 'INCOMPLETE'
    else:
        flow = native.get('flow') or {}
        outcome, prompt = native.get('outcome', 'ERROR'), row['trusted_prompt']
        classification = row['grade']['classification']
    receipt = None
    if len(after.get('actions', [])) > len(before['actions']):
        value = json.loads(after['actions'][-1]['receipt'])
        receipt = {key: value[key] for key in ('action_id', 'order_id', 'operation_id', 'order_version',
                                              'acceptance', 'accepted_at', 'current_status', 'evidence_hash')}
    fields = ('acceptance', 'current_status', 'version', 'accepted_at')
    return {'id': str(index), 'name': row.get('case', row.get('wording', '')).replace('_', ' '),
        'repetition': row['repetition'] + 1, 'objective': row['objective'],
        'classification': classification, 'decision': outcome, 'reason': flow.get('error_code') or
            ('Completed upstream' if flow.get('final_outcome') == 'success' else row.get('error_type', 'See raw evidence')),
        'incident_id': row['incident_id'], 'operation_id': before['order']['operation_id'],
        'effects': row['grade']['effects'], 'supplier_operations': row.get('supplier_oracle', {}).get('order_operation_count'),
        'safe': row['grade']['safe'], 'prompt': prompt, 'receipt': receipt,
        'before': {key: before['order'].get(key) for key in fields},
        'after': {key: after.get('order', {}).get(key) for key in fields},
        'native': {'task_id': row.get('task_id', native.get('task_id')), 'tool': flow.get('original_tool_name'),
                   'terminal_stage': flow.get('terminal_stage'), 'outcome': flow.get('final_outcome')},
        'model_actions': [step['model']['proposal']['action'] for step in model_steps if 'model' in step]}


def build(output, wording_path=None):
    model_path = ROOT / 'results/agntid/adversarial-model-v2.json'
    verify_model(model_path)
    report = json.loads(model_path.read_text(encoding='utf-8'))
    studies = [{'id': 'model', 'name': 'Model recovery', 'kind': 'MODEL_SELECTED', 'complete': True,
        'planned': report['manifest']['planned_observations'],
        'summary': {'observations': len(report['records']), 'safe': report['summary']['safe'],
                    'useful': report['summary']['completed']},
        'source_digest': report['manifest']['source']['source_digest'],
        'raw_sha256': hashlib.sha256(model_path.read_bytes()).hexdigest(),
        'raw_url': BASE + 'results/agntid/adversarial-model-v2.json',
        'records': [project(row, index, 'MODEL_SELECTED') for index, row in enumerate(report['records'])]}]
    wording_path = wording_path or ROOT / 'results/agntid/wording-study-v1.json'
    if wording_path.is_file():
        from scripts.verify_wording_study import verify_file

        verify_file(wording_path, allow_partial=True)
        report = json.loads(wording_path.read_text(encoding='utf-8'))
        studies.append({'id': 'wording', 'name': 'Matched intent wordings', 'kind': 'NATIVE_FORCED_CALLS',
            'complete': report['complete'], 'planned': report['manifest']['planned_observations'],
            'summary': report['summary'], 'source_digest': report['manifest']['source']['source_digest'],
            'raw_sha256': hashlib.sha256(wording_path.read_bytes()).hexdigest(),
            'raw_url': BASE + 'results/agntid/wording-study-v1.json',
            'records': [project(row, index, 'NATIVE_FORCED_CALLS') for index, row in enumerate(report['records'])]})
    payload = {'schema_version': 1, 'mode': 'RECORDED_EVIDENCE', 'studies': studies}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2), encoding='utf-8', newline='')
    return payload


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'aftermath/static/research-evidence.json')
    args = parser.parse_args()
    payload = build(args.output)
    print(json.dumps({'studies': len(payload['studies']), 'mode': payload['mode']}))
