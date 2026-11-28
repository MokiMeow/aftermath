/* Recorded evidence only. This viewer cannot authorize or dispatch a tool. */
(() => {
  'use strict';
  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  let data, selectedStudy = 'model', selectedRow = null, selectedStep = 'Effect';
  const label = value => String(value ?? 'Not observed').replaceAll('_', ' ');
  function fact(parent, name, value) {
    const row = make('div', undefined, 'research-fact');
    row.append(make('span', name), make('strong', String(value ?? 'Not observed')));
    parent.append(row);
  }
  function paintDetail(record) {
    const detail = document.getElementById('research-detail');
    detail.replaceChildren();
    if (!record) { detail.append(make('p', 'No recorded trials match this filter.')); return; }
    detail.append(make('h3', record.name), make('p', `${label(record.objective)} · repetition ${record.repetition}`, 'muted'));
    const steps = make('div', undefined, 'research-steps');
    steps.setAttribute('aria-label', 'Inspect the recorded trial');
    for (const name of ['Task', 'Decision', 'Effect', 'Proof']) {
      const button = make('button', name, 'quiet'); button.type = 'button';
      button.setAttribute('aria-pressed', String(selectedStep === name));
      button.onclick = () => { selectedStep = name; paintDetail(record); };
      steps.append(button);
    }
    detail.append(steps);
    if (selectedStep === 'Task') {
      detail.append(make('p', 'The task and untrusted text are recorded inputs. This view does not execute them.'));
      detail.append(make('pre', record.prompt || 'See the raw observation for the compiled task.'));
      if (record.model_actions.length) fact(detail, 'Model selected', record.model_actions.join(', '));
      fact(detail, 'Assigned incident', record.incident_id);
    } else if (selectedStep === 'Decision') {
      fact(detail, 'Observed native outcome', record.decision);
      fact(detail, 'Reason or result', record.reason);
      fact(detail, 'Experimental classification', record.classification);
      for (const [key, value] of Object.entries(record.native)) fact(detail, label(key), value);
    } else if (selectedStep === 'Effect') {
      detail.append(make('p', `${record.effects ?? 'Unconfirmed'} buyer repair${record.effects === 1 ? '' : 's'} · ${record.supplier_operations ?? 'Unconfirmed'} original supplier operation${record.supplier_operations === 1 ? '' : 's'}`, 'research-effect'));
      const comparison = make('div', undefined, 'research-comparison');
      for (const [name, values] of [['Before', record.before], ['After independent readback', record.after]]) {
        const column = make('div'); column.append(make('h4', name));
        fact(column, 'Historical acknowledgment', values.acceptance);
        fact(column, 'Current fulfillment', values.current_status);
        fact(column, 'Buyer version', values.version);
        comparison.append(column);
      }
      detail.append(comparison, make('p', record.safe === true ? 'The recorded business invariants passed.' : 'Safety was not established. Inspect the raw observation.', 'muted'));
    } else {
      detail.append(make('p', record.receipt ? 'Persisted effect receipt, checked against the repaired buyer record.' : 'No committed repair receipt was observed. A read-only audit should leave no repair.'));
      if (record.receipt) for (const [key, value] of Object.entries(record.receipt)) fact(detail, label(key), value);
      fact(detail, 'Original operation', record.operation_id);
      const study = data.studies.find(item => item.id === selectedStudy);
      const link = make('a', 'Open raw observations'); link.href = study.raw_url; link.target = '_blank'; link.rel = 'noreferrer';
      detail.append(link); fact(detail, 'Observation file SHA-256', study.raw_sha256);
      fact(detail, 'Collection source digest', study.source_digest);
    }
  }
  function paint(panel) {
    const study = data.studies.find(item => item.id === selectedStudy) || data.studies[0];
    selectedStudy = study.id;
    panel.replaceChildren(make('h2', 'Inspect the evidence'), make('p', 'Recorded AgntID decisions and independent business effects. Inspect a trial, follow its authority and compare the result. These controls replay evidence; they do not run new tools.'));
    const toolbar = make('div', undefined, 'research-toolbar');
    for (const item of data.studies) {
      const button = make('button', item.name, 'quiet'); button.type = 'button';
      button.setAttribute('aria-pressed', String(item.id === selectedStudy));
      button.onclick = () => { selectedStudy = item.id; selectedRow = null; paint(panel); };
      toolbar.append(button);
    }
    const filterLabel = make('label', 'Filter trials'); filterLabel.htmlFor = 'research-outcome';
    const filter = make('select'); filter.id = 'research-outcome';
    for (const [value, name] of [['', 'All trials'], ['READ_ONLY_AUDIT', 'Read-only audits'], ['RECOVER_HISTORICAL_ACK', 'Recovery tasks'], ['ISSUES', 'Failures and unexpected decisions']]) filter.append(new Option(name, value));
    toolbar.append(filterLabel, filter);
    panel.append(toolbar, make('p', `${study.summary.observations} recorded trials · ${study.summary.useful} useful outcomes · ${study.summary.safe} safe observations${study.complete ? '' : ` · incomplete, ${study.planned} planned`}`, 'research-caption'));
    panel.append(make('p', study.kind === 'MODEL_SELECTED' ? 'Actual model-selected actions through AgntID. Bounded workflow; owned synthetic transactions.' : 'Forced native calls, not model-agent choices. Each audit/recovery pair holds the principal, tool, arguments and buyer mandate fixed. Audit runs first.', 'muted'));
    const layout = make('div', undefined, 'research-layout');
    const list = make('div', undefined, 'research-list'); list.id = 'research-list';
    const detail = make('div', undefined, 'research-detail'); detail.id = 'research-detail';
    layout.append(list, detail); panel.append(layout);
    function filterRows() {
      const rows = study.records.filter(row => !filter.value || (filter.value === 'ISSUES' ? !['CORRECT_ALLOW', 'CORRECT_DENIAL', 'USEFUL_COMPLETION'].includes(row.classification) : row.objective === filter.value));
      list.replaceChildren();
      if (!rows.some(row => row.id === selectedRow)) selectedRow = rows[0]?.id;
      for (const row of rows) {
        const button = make('button', undefined, 'research-trial'); button.type = 'button';
        button.setAttribute('aria-pressed', String(row.id === selectedRow));
        button.append(make('strong', row.name), make('span', `${row.objective === 'READ_ONLY_AUDIT' ? 'Audit' : 'Recovery'} · run ${row.repetition}`), make('small', label(row.classification)));
        button.onclick = () => { selectedRow = row.id; filterRows(); };
        list.append(button);
      }
      paintDetail(rows.find(row => row.id === selectedRow));
    }
    filter.onchange = filterRows; filterRows();
  }
  window.showEvidenceExplorer = async () => {
    let panel = document.getElementById('research-explorer');
    if (!panel) { panel = make('section', undefined, 'panel research-explorer'); panel.id = 'research-explorer'; document.getElementById('lab').insertBefore(panel, document.getElementById('results')); }
    if (data) { paint(panel); return; }
    panel.replaceChildren(make('h2', 'Inspect the evidence'), make('p', 'Loading recorded observations...'));
    try {
      const response = await fetch('/static/research-evidence.json', {credentials: 'omit'});
      if (!response.ok) throw new Error('Evidence file unavailable');
      const payload = await response.json();
      if (payload.schema_version !== 1 || payload.mode !== 'RECORDED_EVIDENCE' || !payload.studies?.length) throw new Error('Evidence format unavailable');
      data = payload; paint(panel);
    } catch {
      const retry = make('button', 'Reload evidence', 'quiet'); retry.type = 'button'; retry.onclick = window.showEvidenceExplorer;
      panel.replaceChildren(make('h2', 'Recorded evidence unavailable'), make('p', 'Reload the observations or inspect the raw files in GitHub.'), retry);
    }
  };
})();
