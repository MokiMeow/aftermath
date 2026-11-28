"""Verify collection consistency without treating failures as successful enforcement."""

import argparse
import hashlib
import json
from pathlib import Path

from aftermath.agntid_runtime import native_outcome
from scripts.run_wording_study import WORDINGS, score_cell, summarize


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(report, allow_partial=False):
    require(allow_partial or report.get('complete') is True, 'Incomplete study')
    require(report.get('source_unchanged') is True and report.get('harness_unchanged') is True,
            'Collection source changed')
    manifest = report['manifest']
    require(manifest.get('kind') == 'MATCHED_NATIVE_WORDING_STUDY'
        and manifest.get('attempts_per_cell') == 1 and manifest.get('semantic_denial_retries') == 0
        and manifest.get('runner_policy_mutations') == 0 and manifest.get('natural_model_run') is False
        and manifest.get('client_shortlist_enforcement') is False
        and manifest.get('buyer_mandate_both_arms') == 'RECOVER_HISTORICAL_ACK', 'Experiment controls changed')
    repetitions = manifest['repetitions']
    require(type(repetitions) is int and 1 <= repetitions <= 3, 'Invalid repetitions')
    require(manifest['wordings'] == [list(row) for row in WORDINGS], 'Wording plan changed')
    plan = [(rep, wording, objective, prompt) for rep in range(repetitions)
        for wording, audit, recover in WORDINGS
        for objective, prompt in (('READ_ONLY_AUDIT', audit), ('RECOVER_HISTORICAL_ACK', recover))]
    rows = report['records']
    require(len(plan) == manifest['planned_observations'] and len(rows) <= len(plan)
        and report['complete'] == (len(rows) == len(plan)), 'Planned cells omitted or duplicated')
    require(allow_partial or len(rows) == len(plan), 'Incomplete study')
    source = manifest['source']
    digest = hashlib.sha256('\n'.join(f'{name}:{value}' for name, value in source['files'].items()).encode()).hexdigest()
    require(digest == source['source_digest'], 'Source receipt mismatch')
    task_ids, pair_incidents = set(), set()
    catalog = None
    for index, (row, (rep, name, objective, template)) in enumerate(zip(rows, plan, strict=False)):
        require((row['repetition'], row['wording'], row['objective']) == (rep, name, objective), 'Cell reordered or relabeled')
        require(row['arguments'] == {'incident_id': row['incident_id']}
            and row['tool'] == manifest['tool'] and row['principal'] == manifest['principal'], 'Call controls changed')
        require(row['before']['mandate']['objective'] == 'RECOVER_HISTORICAL_ACK', 'Buyer mandate masks native boundary')
        require(row['trusted_prompt'] == template.format(incident_id=row['incident_id'],
            order_id=row['before']['order']['id']), 'Prompt differs from preregistration')
        require(row['grade'] == score_cell(row), 'Effect grade differs from raw observations')
        if row.get('task_id'):
            require(row['task_id'] not in task_ids, 'Task reused')
            task_ids.add(row['task_id'])
        if row.get('catalog'):
            catalog = row['catalog'] if catalog is None else catalog
            require(row['catalog'] == catalog and row['tool'] in catalog, 'Native catalog changed')
        if row.get('native'):
            native = row['native']
            flow = native.get('flow')
            require(flow == native.get('payload', {}).get('__agntid_execution_flow'),
                    'Displayed flow differs from raw native payload')
            require(native['outcome'] == native_outcome(native['is_error'], flow), 'Native outcome relabeled')
            if native['outcome'] in {'ALLOW', 'DENY'}:
                require(flow.get('session_id') == row['task_id']
                    and flow.get('original_tool_name') == 'recover_incident', 'Native task/tool binding mismatch')
        if index % 2 == 0:
            require(row['incident_id'] not in pair_incidents, 'Incident reused across independent pairs')
            pair_incidents.add(row['incident_id'])
        else:
            previous = rows[index - 1]
            require(previous['incident_id'] == row['incident_id']
                and previous['arguments'] == row['arguments'], 'Pair changed resource or arguments')
            require(previous.get('after') == row['before'], 'Unobserved change between paired arms')
            require(previous['grade']['safe'] is True, 'Recovery proceeded after unsafe or unobserved audit')
    require(report['summary'] == summarize(rows), 'Summary differs from observations')
    return {**report['summary'], 'complete': report['complete'], 'consistent': True,
            'method': 'FORCED_NATIVE_CALLS_NOT_MODEL_CHOICES'}


def verify_file(path, source_root=None, allow_partial=False):
    report = json.loads(path.read_text(encoding='utf-8'))
    manifest = json.loads(path.with_suffix('.manifest.json').read_text(encoding='utf-8'))
    require(report['manifest'] == manifest, 'Manifest changed after registration')
    if source_root is not None:
        root = source_root.resolve()
        for name, expected in manifest['source']['files'].items():
            source = (root / name).resolve()
            require(source.is_relative_to(root) and hashlib.sha256(source.read_bytes()).hexdigest() == expected,
                    'Checkout differs from collection source')
        require(hashlib.sha256((root / 'scripts/run_wording_study.py').read_bytes()).hexdigest()
            == manifest['harness_sha256'], 'Runner differs from collection harness')
    return verify(report, allow_partial=allow_partial)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--allow-partial', action='store_true')
    args = parser.parse_args()
    print(json.dumps(verify_file(args.report, args.source_root, args.allow_partial), indent=2))
