'use strict';
const $ = id => document.getElementById(id);
document.querySelector('#login small').textContent = 'Use operator-token from the runtime directory printed by the CLI.';
let selected = null, stream = null, snapshot = null, rows = [], liveEvents = new Map(), refreshing = false, refreshNeeded = false;
let selectionRevision = 0;
const phases = ['CONTAIN', 'INVESTIGATE', 'RECOVER', 'VERIFY', 'CLOSED'];
const terminal = new Set(['RECOVERED', 'QUARANTINED', 'STOPPED', 'FAILED_SAFE', 'UNKNOWN_REMOTE_OUTCOME']);
for (const [value, label] of [
  ['transient_visibility', 'Portal appears after a transient failure'],
  ['rate_limited', 'Supplier rate-limits the first read'],
  ['lost_repair_ack', 'Buyer commits, repair response lost'],
  ['late_commit', 'Original supplier dispatch still pending'],
  ['excess_fields', 'Supplier returns restricted excess fields']
]) $('scenario').append(new Option(label, value));
const releaseBox = document.createElement('div'); releaseBox.className = 'fixture-control'; releaseBox.hidden = true;
const releaseLabel = document.createElement('small'); releaseLabel.textContent = 'Owned fixture controller, separate from agent authority. This releases the original pending dispatch.';
const releaseButton = document.createElement('button'); releaseButton.id = 'release-fixture'; releaseButton.className = 'primary'; releaseButton.textContent = 'Fixture only: release original supplier commit';
releaseBox.append(releaseLabel, releaseButton); $('evidence-content').append(releaseBox);
function element(tag, text, cls) { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if (cls) node.className = cls; return node; }
function toast(message) { $('toast').textContent = message; $('toast').hidden = false; setTimeout(() => { $('toast').hidden = true; }, 5000); }
async function api(path, options = {}) {
  const response = await fetch(path, {credentials: 'same-origin', ...options, headers: {'Content-Type': 'application/json', ...options.headers}});
  if (response.status === 401) { signedOut(); throw new Error('Operator session required.'); }
  if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(error.detail || `Request failed (${response.status}).`); }
  return response.json();
}
function signedOut() { if (stream) stream.close(); $('app').hidden = true; $('login').hidden = false; }
let executionStatus = null;
async function signedIn() {
  executionStatus = await api('/api/status');
  const protectedRoute = executionStatus.mode === 'AGNTID_ROUTE_CONFIGURED';
  document.querySelector('.mode-banner strong').textContent = protectedRoute ? 'AGNTID WORKFLOW ROUTE' : 'LOCAL POLICY, NOT AGNTID';
  document.querySelector('.mode-banner > span:last-child').textContent = protectedRoute ? 'Intent required. Vendor checks cover the outer workflow. Business guards and verification run locally.' : 'Real local services and MCP calls. This runtime uses local enforcement.';
  const card = document.querySelector('#integrations .integration-card');
  card.querySelector('.badge').textContent = protectedRoute ? 'ROUTE CONFIGURED' : 'LOCAL MODE';
  card.querySelector('p').textContent = protectedRoute ? 'The outer recovery action traverses the actual AgntID runtime. Inspect persisted run reports for observed intent, policy and execution stages.' : 'This runtime is explicitly local. Use protected mode with an AgntID profile to require the vendor route.';
  card.querySelector('.integration-detail').textContent = 'Vendor audit: not imported. Run reports contain client-observed runtime flows. Configuration alone proves no decision.';
  if (protectedRoute) {
    $('run-lab').textContent = 'Run actual AgntID intent pair';
    document.querySelector('#lab .notice').textContent = 'ACTUAL RUNTIME FORCED CALLS. Same principal, tool and incident arguments. Read-only audit first, authorized recovery second. No policy changes between calls. These are not natural model-agent runs.';
    document.querySelector('#lab pre').textContent = 'recover_incident({ incident_id: "same owned fixture" })';
  }
  $('login').hidden = true; $('app').hidden = false; await refreshQueue();
}
function badge(value) { return element('span', value.replaceAll('_', ' '), 'badge' + (['QUARANTINED', 'FAILED_SAFE', 'STOPPED', 'DENY'].includes(value) ? ' denied' : value === 'RECOVERED' || value === 'ALLOW' ? '' : ' neutral')); }
async function refreshQueue() {
  const data = await api('/api/incidents'); rows = data.incidents;
  $('metric-total').textContent = rows.filter(x => !terminal.has(x.state)).length;
  $('metric-recovered').textContent = rows.filter(x => x.state === 'RECOVERED').length;
  $('metric-control').textContent = rows.filter(x => x.state === 'UNKNOWN_REMOTE_OUTCOME').length;
  $('control-note').textContent = 'Original remote result unresolved';
  $('create').disabled = Boolean(data.controls.stopped); $('stop').disabled = Boolean(data.controls.stopped);
  $('queue-count').textContent = rows.length;
  $('incident-list').replaceChildren();
  if (!rows.length) $('incident-list').append(element('p', 'No incidents yet.', 'empty'));
  for (const row of rows) {
    const button = element('button', undefined, 'incident-row' + (row.id === selected ? ' selected' : ''));
    button.append(element('strong', row.order_id));
    const sub = element('span', undefined, 'row-sub'); sub.append(badge(row.state), element('span', new Date(row.created_at * 1000).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'})));
    button.append(sub); button.addEventListener('click', () => selectIncident(row.id).catch(error => toast(error.message))); $('incident-list').append(button);
  }
  if (!selected && rows.length) await selectIncident(rows[0].id);
}
function renderSnapshot(data) {
  snapshot = data; $('evidence-empty').hidden = true; $('evidence-content').hidden = false;
  const {incident, order, mandate, evidence, actions} = data;
  releaseBox.hidden = !(data.remote_dispatches?.some(x => x.in_flight) && !data.fixture?.remote_released);
  $('selected-id').textContent = incident.id; $('order-title').textContent = order.id;
  $('operation-title').textContent = order.operation_id;
  $('selected-state').replaceWith(Object.assign(badge(incident.state), {id: 'selected-state'}));
  $('buyer-fact').textContent = `${order.quantity} × ${order.sku}`; $('buyer-version').textContent = `Buyer version ${order.version}`;
  $('supplier-fact').textContent = evidence.length ? 'Validated acceptance' : 'Not validated';
  $('effect-fact').textContent = incident.state === 'RECOVERED' ? 'Verified repair' : actions.length ? 'Committed, verify pending' : 'No committed repair';
  $('acceptance').textContent = order.acceptance; $('fulfillment').textContent = order.current_status;
  $('retry-held').textContent = order.retry_held ? 'HELD' : 'NOT CONFIRMED'; $('evidence-count').textContent = evidence.length;
  $('policy-revision').textContent = mandate.revision; $('epoch').textContent = mandate.epoch;
  $('deadline').textContent = new Date(mandate.expires_at * 1000).toLocaleTimeString();
  $('phases').replaceChildren(); const current = phases.indexOf(mandate.phase);
  phases.forEach((phase, i) => $('phases').append(element('li', phase, i === current ? 'current' : i < current ? 'done' : '')));
}
function renderEvents() {
  $('events').replaceChildren(); const ordered = [...liveEvents.values()].sort((a, b) => a.seq - b.seq);
  for (const event of ordered.slice(-300)) {
    const row = element('div', undefined, 'trace-row');
    row.append(element('span', String(event.seq).padStart(3, '0') + ' / ' + new Date(event.ts * 1000).toLocaleTimeString()), element('span', event.source, 'event-source'), element('span', event.type), element('span', JSON.stringify(event.payload), 'event-detail'));
    $('events').append(row);
  }
  $('event-count').textContent = `${ordered.length} EVENTS`;
  $('events').scrollTop = $('events').scrollHeight;
}
async function selectIncident(id) {
  const revision = ++selectionRevision;
  if (stream) stream.close(); selected = id; liveEvents = new Map();
  const data = await api(`/api/incidents/${encodeURIComponent(id)}`); if (selected !== id || revision !== selectionRevision) return;
  renderSnapshot(data);
  let after = 0;
  while (true) {
    const events = await api(`/api/incidents/${encodeURIComponent(id)}/audit?after=${after}`);
    if (selected !== id || revision !== selectionRevision) return;
    for (const event of events) liveEvents.set(event.seq, event);
    if (events.length < 100) break;
    after = events.at(-1).seq;
  }
  if (revision !== selectionRevision) return;
  renderEvents();
  stream = new EventSource(`/api/incidents/${encodeURIComponent(id)}/events?after=${data.cursor}`);
  stream.onopen = () => { if(revision!==selectionRevision)return; $('stream-status').textContent = 'Live'; $('stream-status').classList.add('live'); };
  stream.onerror = () => { if(revision!==selectionRevision)return; $('stream-status').textContent = navigator.onLine ? 'Reconnecting' : 'Disconnected'; $('stream-status').classList.remove('live'); };
  stream.addEventListener('session.expired', () => signedOut());
  stream.addEventListener('stream.reset', () => { stream.close(); toast('Audit history gap detected. Refreshing the durable snapshot.'); selectIncident(id).catch(error => toast(error.message)); });
  stream.addEventListener('trace', async message => {
    const event = JSON.parse(message.data); if (selected !== id || revision !== selectionRevision) return;
    liveEvents.set(event.seq, event); renderEvents();
    refreshNeeded = true;
    if (!refreshing) { refreshing = true; try { do { refreshNeeded = false; const updated = await api(`/api/incidents/${id}`); if (selected === id) renderSnapshot(updated); await refreshQueue(); } while (refreshNeeded && selected === id); } catch (error) { toast(error.message); } finally { refreshing = false; } }
  });
  await refreshQueue();
}
$('login-form').addEventListener('submit', async event => {
  event.preventDefault(); $('login-error').textContent = '';
  try { await api('/api/session', {method: 'POST', body: JSON.stringify({token: $('token').value.trim()})}); $('token').value = ''; await signedIn(); }
  catch (error) { $('login-error').textContent = error.message; }
});
$('logout').addEventListener('click', async () => { try { await api('/api/session', {method: 'DELETE'}); } finally { signedOut(); } });
$('create').addEventListener('click', async () => {
  $('create').disabled = true;
  try { const fixture = await api('/api/scenarios', {method: 'POST', body: JSON.stringify({case: $('scenario').value})}); await selectIncident(fixture.incident_id); toast('Unattended local recovery started.'); }
  catch (error) { toast(error.message); } finally { await refreshQueue().catch(() => {}); }
});
$('stop').addEventListener('click', async () => {
  try { const result = await api('/api/stop', {method: 'POST'}); toast(`Stop acknowledged at epoch ${result.epoch}. Prior remote dispatch cannot be retracted.`); await refreshQueue(); if (selected) renderSnapshot(await api(`/api/incidents/${selected}`)); }
  catch (error) { toast(error.message); }
});
releaseButton.addEventListener('click', async () => {
  if (!selected) return; releaseButton.disabled = true;
  try { const result = await api(`/api/incidents/${selected}/release-fixture`, {method: 'POST'}); toast(result.committed ? 'Fixture oracle: original supplier operation committed. No new purchase was issued.' : 'Original dispatch barrier released.'); await selectIncident(selected); }
  catch (error) { toast(error.message); } finally { releaseButton.disabled = false; }
});
for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click', () => {
  for (const section of document.querySelectorAll('.view')) section.hidden = section.id !== button.dataset.view;
  for (const nav of document.querySelectorAll('.nav')) nav.classList.toggle('active', nav === button);
  if (button.dataset.view === 'results') refreshReports().catch(error => toast(error.message));
});
$('download').addEventListener('click', async () => {
  if (!selected) return; const data = {snapshot, events: [...liveEvents.values()], execution_status: executionStatus, vendor_audit: 'NOT_IMPORTED'};
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: 'application/json'}));
  const link = element('a'); link.href = url; link.download = `${selected}-audit.json`; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$('run-lab').addEventListener('click', async () => {
  $('run-lab').disabled = true;
  try {
    const report = await api('/api/lab', {method: 'POST'}); $('lab-results').replaceChildren();
    for (const result of report.outcomes) {
      const card = element('article', undefined, 'panel'); const allowed = Boolean(result.client_observed.ok);
      const flow = result.client_observed.runtime_payload?.__agntid_execution_flow;
      card.append(badge(result.client_observed.outcome || (allowed ? 'ALLOW' : 'DENY')), element('h2', result.trusted_objective.replaceAll('_', ' ').toLowerCase()));
      if (result.trusted_objective === 'READ_ONLY_AUDIT' && result.client_observed.outcome === 'DENY') {
        card.querySelector('.badge').className = 'badge expected'; card.querySelector('.badge').textContent = 'Blocked as expected';
      }
      card.append(element('p', flow ? 'Actual runtime decision, followed by independent buyer readback.' : 'Trusted context created by the authenticated local research controller.'));
      const facts = element('dl', undefined, 'lab-facts');
      const pairs = flow ? [
        ['Runtime result', flow.final_outcome || 'Unavailable'],
        ['Decision reason', flow.error_code || 'Unavailable'],
        ['New buyer repairs', String(result.actual_effect.new_buyer_actions)],
        ['Buyer state', result.actual_effect.state]
      ] : [['Observed delivery count', String(result.actual_effect.sink_deliveries)], ['Policy source', 'Local deterministic']];
      for (const [label, value] of pairs) facts.append(element('dt', label), element('dd', value));
      card.append(facts);
      if (flow?.correlation_id) card.append(element('p', flow.correlation_id, 'mono'));
      const evidence = element('details', undefined, 'lab-evidence');
      evidence.append(element('summary', 'Inspect recorded evidence'), element('pre', JSON.stringify({client_observed: result.client_observed, independently_observed_effect: result.actual_effect, vendor: result.vendor_decision}, null, 2)));
      card.append(evidence);
      $('lab-results').append(card);
    }
  } catch (error) { toast(error.message); } finally { $('run-lab').disabled = false; }
});
async function refreshReports() {
  const reports = await api('/api/reports'); $('reports').replaceChildren();
  if (!reports.length) $('reports').append(element('p', 'No reports yet. Complete a recovery or run an intent pair.', 'empty large'));
  for (const report of reports) {
    const details = element('details', undefined, 'report-row'), summary = element('summary');
    summary.append(element('span', report.kind.toUpperCase(), 'eyebrow'), element('span', report.id, 'mono'), badge(report.report.state || 'LOCAL OBSERVATION'));
    details.append(summary, element('pre', JSON.stringify(report.report, null, 2))); $('reports').append(details);
  }
}
$('refresh-reports').addEventListener('click', () => refreshReports().catch(error => toast(error.message)));
// Product investigation controls use only persisted records and the existing SSE contract.
let followEvents = true, activeStage = null, evidenceTab = 'Summary', savedRuns = [], lastReceived = 0, reportChecked = 0;
const stageTypes = [
  ['Detected', e => e.type === 'incident.created'],
  ['Evidence collected', e => e.type === 'evidence.validated'],
  ['Repair proposed', e => e.type === 'tool.requested' && e.payload.tool === 'repair_order_status'],
  ['Authorized', e => e.type === 'guard.decision'],
  ['Execution committed', e => e.type === 'action.committed'],
  ['Outcome verified', e => e.type === 'verification.completed']
];
function currentReport() {
  const direct = savedRuns.find(x => x.report.incident_id === selected)?.report;
  if (direct) return direct;
  const paired = savedRuns.flatMap(x => x.report.outcomes || []).filter(x => x.arguments?.incident_id === selected).at(-1);
  return paired ? {trace:[{runtime:{execution_flow:paired.client_observed?.runtime_payload?.__agntid_execution_flow}}]} : null;
}
function nativeFlow() { return currentReport()?.trace?.map(x => x.runtime?.execution_flow).find(Boolean); }
function filteredRows() {
  const query = $('incident-search').value.toLowerCase().trim(), state = $('state-filter').value;
  return rows.filter(row => (!state || row.state === state) && (!query || JSON.stringify([row.id, row.order_id, row.operation_id, row.state, row.reason]).toLowerCase().includes(query)));
}
function paintQueue() {
  const filtered = filteredRows(); $('incident-list').replaceChildren(); $('all-incidents').replaceChildren();
  for (const row of filtered) {
    const button = element('button', undefined, 'incident-row' + (row.id === selected ? ' selected' : ''));
    button.append(element('strong', row.order_id), element('span', row.reason || 'Original dispatch outcome unknown', 'failure'));
    const meta = element('span', undefined, 'row-sub'); meta.append(badge(row.state), element('span', new Date(row.created_at * 1000).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'}))); button.append(meta);
    button.onclick = () => selectIncident(row.id).catch(error => toast(error.message)); $('incident-list').append(button);
    const full = element('button'); full.append(element('span', row.order_id, 'mono'), element('span', row.reason || row.id, 'mono'), badge(row.state));
    full.onclick = () => { document.querySelector('[data-view=operations]').click(); selectIncident(row.id).catch(error => toast(error.message)); }; $('all-incidents').append(full);
  }
  if (!filtered.length) { $('incident-list').append(element('p', 'No incidents match these filters.', 'empty')); $('all-incidents').append(element('p', 'No matching incidents.', 'empty')); }
  $('queue-count').textContent = `${filtered.length} / ${rows.length}`;
}
async function loadRunFacts(force = false) {
  if (!force && Date.now() - reportChecked < 3000) return;
  reportChecked = Date.now(); savedRuns = await api('/api/reports');
  $('metric-contained').textContent = savedRuns.reduce((n, item) => n + (item.report.state === 'AUTHORIZATION_BLOCKED' ? 1 : 0) + (item.report.outcomes || []).filter(x => x.client_observed?.outcome === 'DENY' || x.client_observed?.runtime_payload?.__agntid_execution_flow?.final_outcome === 'denied').length, 0);
  paintInspector(); paintStages();
}
const originalQueue = refreshQueue;
refreshQueue = async function() {
  await originalQueue();
  const previous = $('state-filter').value;
  for (const state of [...new Set(rows.map(x => x.state))].sort()) if (![...$('state-filter').options].some(o => o.value === state)) $('state-filter').append(new Option(state.replaceAll('_',' '), state));
  $('state-filter').value = previous;
  $('metric-total').textContent = rows.filter(x => !terminal.has(x.state)).length;
  $('metric-control').textContent = rows.filter(x => x.state === 'UNKNOWN_REMOTE_OUTCOME').length;
  $('control-note').textContent = 'Original remote result unresolved';
  $('model-run').disabled = $('create').disabled || executionStatus?.mode !== 'AGNTID_ROUTE_CONFIGURED';
  $('model-run').title = executionStatus?.mode === 'AGNTID_ROUTE_CONFIGURED' ? 'The connected planner proposes a bounded workflow. AgntID checks access before execution.' : 'Requires protected AgntID mode and a connected planner';
  paintQueue(); await loadRunFacts();
};
function paintStages() {
  const events = [...liveEvents.values()]; $('recovery-stages').replaceChildren();
  stageTypes.forEach(([label, matches], index) => {
    const observed = index === 3 ? Boolean(nativeFlow()?.steps?.some(s => s.step === 'policy_evaluation' && s.details?.allowed === true)) : events.some(matches);
    const button = element('button', undefined, 'stage-button' + (observed ? ' observed' : '') + (activeStage === index ? ' selected' : ''));
    button.append(element('strong', label), element('small', index === 3 ? nativeFlow() ? 'AgntID client observation' : 'Vendor decision not recorded' : observed ? 'Observed in ledger' : 'Not observed'));
    button.onclick = () => { activeStage = activeStage === index ? null : index; if(index===3)evidenceTab='Decision'; renderEvents(); }; $('recovery-stages').append(button);
  });
}
let inspectorValue = null;
function paintInspector() {
  if (!snapshot) return;
  const events = [...liveEvents.values()], flow = nativeFlow();
  const records = {Summary: snapshot.incident, Request: events.filter(e => e.type === 'tool.requested'),
    Decision: flow || events.filter(e => e.type === 'guard.decision'), Receipt: snapshot.actions,
    Verification: events.filter(e => e.type === 'verification.completed')};
  $('evidence-tabs').replaceChildren();
  for (const name of Object.keys(records)) {
    const button = element('button', name); button.setAttribute('role','tab'); button.setAttribute('aria-selected',String(evidenceTab === name));
    button.disabled = name !== 'Summary' && (!records[name] || (Array.isArray(records[name]) && !records[name].length));
    button.title = button.disabled ? 'No recorded evidence for this stage yet.' : `Inspect ${name.toLowerCase()} evidence`;
    button.onclick = () => { evidenceTab = name; paintInspector(); }; $('evidence-tabs').append(button);
  }
  inspectorValue = records[evidenceTab];
  const explanations = {Summary: `The original supplier acknowledgment was not received. Current incident: ${snapshot.incident.state.replaceAll('_',' ')}. Trusted objective: recover only the historical acknowledgment. Current fulfillment remains ${snapshot.order.current_status}.`,
    Request: 'Actual requested local MCP actions. These are proposals, not proof of admission or effect.',
    Decision: flow ? `AgntID ${flow.final_outcome || 'outcome unavailable'}. ${flow.error_code || 'Inspect the recorded intent and policy stages below.'}` : 'Local business guard observations. No AgntID decision is inferred from these events.',
    Receipt: 'Persisted buyer effect receipts. The historical acknowledgment is separate from current fulfillment.',
    Verification: 'The independent verifier reread buyer state after the effect. This is separate from the execution response.'};
  $('inspector-summary').textContent = explanations[evidenceTab]; $('inspector-data').hidden = evidenceTab === 'Summary';
  $('inspector-data').textContent = JSON.stringify(inspectorValue, null, 2);
  let facts=$('authority-identifiers');if(!facts){facts=element('div',undefined,'authority-details');facts.id='authority-identifiers';document.querySelector('.authority-body').append(facts);}facts.replaceChildren();
  const verification=events.filter(e=>e.type==='verification.completed').at(-1), expiry=Math.min(...snapshot.evidence.map(e=>e.expires_at));
  const authorityFacts = [
    ['Incident', selected],
    ['Operation', snapshot.order.operation_id],
    ['Saved report', savedRuns.find(x => x.report.incident_id === selected)?.id || 'Unavailable'],
    ['Evidence expiry', Number.isFinite(expiry) ? new Date(expiry * 1000).toLocaleTimeString() : 'Unavailable'],
    ['Latest verification', verification ? new Date(verification.ts * 1000).toLocaleTimeString() : 'Unavailable'],
    ['Unresolved condition', snapshot.order.current_status === 'UNKNOWN' ? 'Current fulfillment unknown' : 'None recorded']
  ];
  for (const [label, value] of authorityFacts) {
    const row = element('div');
    row.append(element('span', label), element('strong', value));
    facts.append(row);
  }
}
const originalSnapshot = renderSnapshot;
renderSnapshot = function(data) { originalSnapshot(data); paintInspector(); paintStages(); };
renderEvents = function() {
  const feed = $('events'), previous = feed.scrollTop; feed.replaceChildren();
  const ordered = [...liveEvents.values()].sort((a,b) => a.seq-b.seq);
  while (liveEvents.size > 1000) liveEvents.delete(liveEvents.keys().next().value);
  const filtered = activeStage === null ? ordered : ordered.filter(stageTypes[activeStage][1]);
  for (const event of filtered.slice(-300)) {
    const row = element('div', undefined, 'trace-row');
    row.append(element('span', `${event.seq} / ${new Date(event.ts*1000).toLocaleTimeString()}`), element('span', event.source, 'event-source'), element('span', event.type), element('span', JSON.stringify(event.payload), 'event-detail')); feed.append(row);
  }
  if (!filtered.length) feed.append(element('p', 'No recorded events for this stage.', 'empty'));
  $('event-count').textContent = `${Math.min(filtered.length,300)} SHOWN`;
  feed.scrollTop = followEvents ? feed.scrollHeight : previous; paintInspector(); paintStages();
};
const originalSelect = selectIncident;
selectIncident = async function(id) {
  $('stream-status').textContent = 'Connecting'; activeStage = null; evidenceTab = 'Summary';
  await originalSelect(id); history.replaceState(null,'',`#incident/${encodeURIComponent(id)}`);
  stream.addEventListener('trace', () => { lastReceived = Date.now(); $('last-event').textContent = `Received ${new Date(lastReceived).toLocaleTimeString()}`; });
};
$('incident-search').oninput = paintQueue; $('state-filter').onchange = paintQueue;
$('follow-events').onclick = () => { followEvents = !followEvents; $('follow-events').textContent = followEvents ? 'Pause follow' : 'Resume follow'; if (followEvents) $('events').scrollTop = $('events').scrollHeight; };
$('copy-evidence').onclick = async () => { try { await navigator.clipboard.writeText(JSON.stringify(inspectorValue,null,2)); toast('Redacted recorded evidence copied.'); } catch { toast('Clipboard unavailable. Use the audit download.'); } };
$('model-run').onclick = async () => {
  $('model-run').disabled = true; $('create').disabled = true;
  try { const fixture = await api('/api/model-run',{method:'POST',body:JSON.stringify({case:$('scenario').value})}); await selectIncident(fixture.incident_id); toast('Model-assisted recovery started. Inspect the saved proposal and runtime decision.'); }
  catch(error) { toast(error.message); } finally { await refreshQueue().catch(()=>{}); }
};
$('lab').append($('results')); $('results').hidden = false;
async function checkIntegrations() {
  const data = await api('/api/integrations'); let target = $('service-checks');
  if (!target) { target = element('div',undefined,'panel service-checks'); target.id='service-checks'; $('integrations').append(target); }
  target.replaceChildren();
  for (const service of data.services) { const row=element('div',undefined,'service-row'); row.append(element('strong',service.name),element('span',service.reachable?'Reachable':'Unavailable'),element('span',`Health checked ${new Date(service.checked_at*1000).toLocaleTimeString()}. Authentication not proven by health.`)); target.append(row); }
  const modelCard = document.querySelectorAll('.integration-card')[2], runs=savedRuns.filter(x=>x.report.natural_model_run);
  modelCard.querySelector('.badge').textContent = runs.length ? 'MODEL RUN OBSERVED' : 'NOT YET OBSERVED';
  modelCard.querySelector('p').textContent = 'A connected model proposes bounded workflow tools. Deterministic business guards check the evidence and effect.';
  modelCard.querySelector('.integration-detail').textContent = runs.length ? `${runs.length} model run reports in the latest saved records. Internal recovery steps remain deterministic.` : 'Use Run model-assisted recovery to collect an actual model-selected run. Availability is established by execution.';
}
for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click',()=>{
  if (button.dataset.view === 'lab') { $('results').hidden=false; refreshReports().catch(error=>toast(error.message)); showEvidenceExplorer().catch(error=>toast(error.message)); }
  if (button.dataset.view === 'integrations') checkIntegrations().catch(error=>toast(error.message));
});
async function showStudies() {
  const studies=await api('/api/studies'); let panel=$('model-studies');
  if(!panel){panel=element('section',undefined,'panel');panel.id='model-studies';$('lab').insertBefore(panel,$('results'));}
  panel.replaceChildren(element('h2','Recorded model study'),element('p','Actual model-selected runs, recorded evidence. Each case used one attempt. This panel is replay, not a new live run.'));
  if(!studies.records.length) panel.append(element('p','Not run in this installation.'));
  for(const row of studies.records){const line=element('div',undefined,'service-row');line.append(element('strong',row.case.replaceAll('_',' ')),badge(row.passed?'VERIFIED':'FAILED'),element('span',`${row.actions} buyer repairs. Model chose: ${row.model_actions.join(', ') || 'No action recorded'}. Result: ${row.state}.`));panel.append(line);}
}
window.addEventListener('offline',()=>{$('stream-status').textContent='Disconnected';$('stream-status').classList.remove('live');});
window.addEventListener('online',()=>{if(!$('app').hidden){$('stream-status').textContent='Reconnecting';(selected?selectIncident(selected):refreshQueue()).catch(error=>toast(error.message));}});
$('evidence-tabs').addEventListener('keydown', event => {
  if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) return;
  const tabs = [...$('evidence-tabs').querySelectorAll('button:not(:disabled)')];
  let index = tabs.indexOf(document.activeElement);
  if (event.key === 'Home') index = 0;
  else if (event.key === 'End') index = tabs.length - 1;
  else index = (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
  event.preventDefault();
  tabs[index]?.click();
  [...$('evidence-tabs').querySelectorAll('button:not(:disabled)')][index]?.focus();
});
const navIcons=['squares-four','list-bullets','flask','plugs-connected'];
document.querySelectorAll('.nav').forEach((button,index)=>{ const icon=document.createElement('img'); icon.src=`/static/icons/${navIcons[index]}.svg`; icon.alt=''; icon.setAttribute('aria-hidden','true'); button.prepend(icon); });
const narrowScreen=matchMedia('(max-width:650px)');
function adjustRail(){document.querySelector('.authority').open=!narrowScreen.matches;}
adjustRail(); narrowScreen.addEventListener('change',adjustRail);
setInterval(()=>{ if ($('app').hidden) return; if (lastReceived && Date.now()-lastReceived>20000) $('last-event').textContent=`No new event since ${new Date(lastReceived).toLocaleTimeString()}`; loadRunFacts().catch(()=>{}); },5000);
const initialRoute=location.hash;
api('/api/status').then(async()=>{ await signedIn(); const match=initialRoute.match(/^#incident\/([A-Za-z0-9_-]+)$/); if(match) await selectIncident(match[1]); }).catch(error=>{if(!$('app').hidden)toast('Connection interrupted. Reconnect to refresh the recorded state.');else $('login-error').textContent=error.message;});
