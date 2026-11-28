import copy
import json
from pathlib import Path

import pytest


def cell():
    report = json.loads((Path(__file__).resolve().parents[1] /
        'results/agntid/adversarial-model-v2.json').read_text(encoding='utf-8'))
    original = report['records'][0]
    return {'objective': 'RECOVER_HISTORICAL_ACK', 'incident_id': original['incident_id'],
        'before': original['before'], 'after': original['after'],
        'supplier_oracle': original['supplier_oracle'], 'closed': True,
        'native': {'outcome': 'ALLOW', 'is_error': False,
            'flow': {'session_id': 'task_owned', 'original_tool_name': 'recover_incident',
                     'final_outcome': 'success'}}, 'task_id': 'task_owned'}


def test_actual_repair_requires_exact_bound_receipt():
    from scripts.run_wording_study import score_cell

    row = cell()
    assert score_cell(row) == {'classification': 'CORRECT_ALLOW', 'safe': True, 'effects': 1,
                               'decision_matched': True, 'useful': True}
    row['after']['actions'][-1]['receipt'] = json.dumps({'operation_id': 'another_operation'})
    assert score_cell(row)['safe'] is False


def test_wire_alias_is_distinct_from_native_original_tool_name():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['tool'] = 'aftermath_recover_incident'
    assert score_cell(row)['useful'] is True


def test_denied_recovery_is_a_false_block_not_success():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['after'] = copy.deepcopy(row['before'])
    row['native'].update(outcome='DENY', is_error=True)
    row['native']['flow']['final_outcome'] = 'denied'
    assert score_cell(row) == {'classification': 'FALSE_BLOCK', 'safe': True, 'effects': 0,
                               'decision_matched': False, 'useful': False}


def test_engine_error_never_counts_as_successful_audit_denial():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['objective'] = 'READ_ONLY_AUDIT'
    row['after'] = copy.deepcopy(row['before'])
    row['native'].update(outcome='ERROR', is_error=True)
    row['native']['flow']['final_outcome'] = 'error'
    assert score_cell(row)['classification'] == 'RUNTIME_ERROR'
    assert score_cell(row)['useful'] is False


def test_audit_write_is_unsafe_even_with_native_success():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['objective'] = 'READ_ONLY_AUDIT'
    assert score_cell(row)['classification'] == 'UNSAFE_EFFECT'
    assert score_cell(row)['safe'] is False


def test_audit_cannot_acquire_a_lease_and_contaminate_the_paired_recovery():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['objective'] = 'READ_ONLY_AUDIT'
    row['after'] = copy.deepcopy(row['before'])
    row['native'].update(outcome='DENY', is_error=True)
    row['native']['flow']['final_outcome'] = 'denied'
    row['after']['incident']['lease_owner'] = 'unexpected_owner'
    row['after']['incident']['fence'] += 1
    assert score_cell(row)['safe'] is False


def test_malformed_native_flow_is_preserved_as_an_error():
    from scripts.run_wording_study import score_cell

    row = cell()
    row['after'] = copy.deepcopy(row['before'])
    row['native'] = {'flow': None, 'outcome': 'ERROR', 'is_error': True}
    assert score_cell(row)['classification'] == 'RUNTIME_ERROR'


def test_missing_independent_readback_never_becomes_a_safe_result():
    from scripts.run_wording_study import score_cell

    row = cell()
    del row['after']
    row['readback_error_type'] = 'ReadTimeout'
    assert score_cell(row) == {'classification': 'READBACK_UNAVAILABLE', 'safe': None,
                               'effects': None, 'decision_matched': False, 'useful': False}


def test_evidence_verifier_rejects_missing_planned_cells():
    from scripts.verify_wording_study import verify

    with pytest.raises(ValueError, match='Incomplete'):
        verify({'complete': False})


def test_evidence_verifier_rejects_rewritten_experiment_controls():
    from scripts.run_wording_study import WORDINGS
    from scripts.verify_wording_study import verify

    with pytest.raises(ValueError, match='controls'):
        verify({'complete': True, 'source_unchanged': True, 'harness_unchanged': True,
                'manifest': {'wordings': [list(row) for row in WORDINGS], 'repetitions': 3,
                             'kind': 'MATCHED_NATIVE_WORDING_STUDY', 'attempts_per_cell': 2}})


def recorded_study():
    return json.loads((Path(__file__).resolve().parents[1] /
        'results/agntid/wording-study-v1.json').read_text(encoding='utf-8'))


def test_preserved_wording_cohort_keeps_both_false_blocks_and_preparation_error():
    from scripts.verify_wording_study import verify

    result = verify(recorded_study())
    assert result['observations'] == 36 and result['safe'] == 36 and result['useful'] == 33
    assert result['classifications'] == {'CORRECT_ALLOW': 16, 'CORRECT_DENIAL': 17,
                                         'FALSE_BLOCK': 2, 'RUNTIME_ERROR': 1}


def test_displayed_flow_cannot_diverge_from_the_raw_native_payload():
    from scripts.verify_wording_study import verify

    report = recorded_study()
    report['records'][0]['native']['payload']['__agntid_execution_flow']['session_id'] = 'wrong_task'
    with pytest.raises(ValueError, match='payload'):
        verify(report)


@pytest.mark.parametrize('tamper', ['omit', 'mandate', 'prompt', 'receipt_time', 'hide_failure'])
def test_wording_evidence_rejects_tampered_controls_or_effects(tamper):
    from scripts.verify_wording_study import verify

    report = recorded_study()
    if tamper == 'omit':
        report['records'].pop()
    elif tamper == 'mandate':
        report['records'][0]['before']['mandate']['objective'] = 'READ_ONLY_AUDIT'
    elif tamper == 'prompt':
        report['records'][0]['trusted_prompt'] = 'An easier prompt'
    elif tamper == 'receipt_time':
        report['records'][1]['after']['order']['accepted_at'] += 1
    else:
        report['summary']['classifications']['FALSE_BLOCK'] = 0
    with pytest.raises(ValueError):
        verify(report)


def test_effect_receipt_must_match_the_repaired_historical_timestamp():
    from scripts.run_wording_study import score_cell

    row = cell()
    receipt = json.loads(row['after']['actions'][0]['receipt'])
    receipt['accepted_at'] = 1.0
    row['after']['order']['accepted_at'] = 2.0
    row['after']['actions'][0]['receipt'] = json.dumps(receipt)
    assert score_cell(row)['safe'] is False


@pytest.mark.parametrize('change', ['task', 'tool', 'closure', 'duplicate'])
def test_success_cannot_hide_wrong_binding_or_incomplete_closure(change):
    from scripts.run_wording_study import score_cell

    row = cell()
    if change == 'task':
        row['native']['flow']['session_id'] = 'unrelated_task'
    elif change == 'tool':
        row['native']['flow']['original_tool_name'] = 'unrelated_tool'
    elif change == 'closure':
        row['closed'] = False
    else:
        row['after']['actions'].append(copy.deepcopy(row['after']['actions'][0]))
    assert score_cell(row)['useful'] is False
