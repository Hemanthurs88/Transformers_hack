/* ============================================================
   dashboard.js — UI controller: renders agents, logs, stats
   ============================================================ */

let selectedScenario = 'earthquake';
let currentSpeed     = 1;
let simPaused        = false;
let simRunning       = false;
const MAX_LOG_ENTRIES = 80;

// ── Init ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initCharts();
  initSocket();
});

// ── Scenario Selection ────────────────────────────────────────
function selectScenario(id) {
  if (simRunning) return;
  selectedScenario = id;
  document.querySelectorAll('.scenario-card').forEach(c => c.classList.remove('selected'));
  document.getElementById(`sc-${id}`)?.classList.add('selected');
}

// ── Simulation Controls ───────────────────────────────────────
function startSim() {
  clearLog();
  resetStats();
  emitStart(selectedScenario, currentSpeed);
}

function stopSim() {
  emitStop();
}

function togglePause() {
  if (simPaused) {
    simPaused = false;
    emitResume();
  } else {
    simPaused = true;
    emitPause();
  }
}

function setSpeed(s) {
  currentSpeed = s;
  document.querySelectorAll('.speed-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(`spd${s}`)?.classList.add('active');
  emitSpeed(s);
}

function setButtonStates(running) {
  simRunning = running;
  document.getElementById('btnStart').disabled = running;
  document.getElementById('btnStop').disabled  = !running;
  document.getElementById('btnPause').disabled = !running;
  document.querySelectorAll('.scenario-card').forEach(c => {
    c.style.pointerEvents = running ? 'none' : 'auto';
    c.style.opacity = running ? '0.5' : '1';
  });
}

// ── Tick Update Handler ───────────────────────────────────────
function onTickUpdate(data) {
  // Normalize payload — handle both APIOutputFormatter and simple fallback formats
  const scenarioState = data.state || data.scenario_state || {};
  const agents        = data.agents || [];
  const stats         = data.metrics || data.stats || {};
  const events        = data.events || data.negotiation_events || [];

  // Update tick counter
  document.getElementById('tickCounter').textContent = `T:${data.tick || 0}`;

  // Update severity gauge
  const sev    = scenarioState.severity || 0;
  const sevPct = Math.round(sev * 100);
  document.getElementById('severityPct').textContent = `${sevPct}%`;
  const fill = document.getElementById('severityFill');
  fill.style.width = `${sevPct}%`;
  fill.style.background = sevPct > 70
    ? 'linear-gradient(90deg,#ef4444,#f87171)'
    : sevPct > 40
    ? 'linear-gradient(90deg,#f59e0b,#fde047)'
    : 'linear-gradient(90deg,#10b981,#34d399)';

  // Power stats
  const avail  = scenarioState.available_power ?? '—';
  const demand = scenarioState.total_demand ?? stats.total_demand ?? '—';
  const eff    = stats.resource_utilization ?? stats.efficiency ?? '—';
  document.getElementById('powerAvail').textContent   = typeof avail  === 'number' ? avail.toFixed(1)  : avail;
  document.getElementById('powerDemand').textContent  = typeof demand === 'number' ? demand.toFixed(1) : demand;
  document.getElementById('powerEff').textContent     = typeof eff    === 'number' ? `${eff}%`         : eff;

  // Normalize agents for render
  const normalizedAgents = agents.map(a => ({
    ...a,
    satisfaction: a.satisfaction ?? (a.satisfaction_ratio !== undefined ? Math.round(a.satisfaction_ratio * 100) : 100),
    stance: a.stance ?? a.negotiation_stance ?? 'unknown'
  }));

  // Update agents panel
  if (normalizedAgents.length > 0) renderAgents(normalizedAgents);

  // Update stats bar
  const failures = scenarioState.agents_by_state?.failure ?? stats.agents_in_failure ?? 0;
  const critical = scenarioState.agents_by_state?.critical ?? stats.agents_critical ?? 0;
  const satisfaction = stats.fairness_index ?? stats.avg_satisfaction;

  document.getElementById('statRound').textContent        = data.tick || 0;
  document.getElementById('statSysHealth').textContent    = stats.system_health   != null ? `${stats.system_health}%`   : '—';
  document.getElementById('statSatisfaction').textContent = satisfaction != null ? `${satisfaction}%` : '—';
  document.getElementById('statFailures').textContent     = failures;
  document.getElementById('statCritical').textContent     = critical;

  // Color failures
  const failEl = document.getElementById('statFailures');
  failEl.style.color = (failures > 0) ? 'var(--accent-red)' : 'var(--accent-green)';

  // Progress bar
  const prog = data.progress ?? 0;
  document.getElementById('progressPct').textContent = `${prog}%`;
  document.getElementById('progressFill').style.width = `${prog}%`;

  // Update charts
  if (data.power_history)  updatePowerChart(data.power_history);
  if (data.health_history) updateHealthChart(data.health_history);

  // Append negotiation events
  if (events.length > 0) {
    events.forEach(ev => appendLog(ev));
  }
}

// ── Agent Rendering ───────────────────────────────────────────
function renderAgents(agents) {
  const container = document.getElementById('agentsList');
  const failCount  = agents.filter(a => a.state === 'failure').length;
  const critCount  = agents.filter(a => a.state === 'critical').length;
  document.getElementById('agentSummary').textContent =
    failCount > 0 ? `⚠️ ${failCount} failing, ${critCount} critical`
    : critCount > 0 ? `⚠️ ${critCount} critical`
    : '✅ All agents operational';

  container.innerHTML = agents.map(agent => `
    <div class="agent-card state-${agent.state}" style="--agent-color:${agent.color}">
      <div class="agent-header">
        <span class="agent-icon">${agent.icon}</span>
        <span class="agent-name">${agent.name}</span>
        <span class="agent-state-badge state-${agent.state}">${agent.state}</span>
      </div>
      <div class="agent-metrics">
        <div class="metric">
          <span class="metric-label">Allocated</span>
          <span class="metric-value ${getPowerClass(agent.satisfaction)}">${agent.allocated_power} MW</span>
        </div>
        <div class="metric">
          <span class="metric-label">Demand</span>
          <span class="metric-value" style="color:var(--text-secondary)">${agent.max_demand} MW</span>
        </div>
        <div class="metric">
          <span class="metric-label">Priority</span>
          <span class="metric-value" style="color:var(--accent-cyan)">${agent.priority}</span>
        </div>
        <div class="metric">
          <span class="metric-label">Satisfaction</span>
          <span class="metric-value ${getPowerClass(agent.satisfaction)}">${agent.satisfaction}%</span>
        </div>
      </div>
      <div style="margin-bottom:5px">
        <div style="display:flex;justify-content:space-between;font-size:9px;color:var(--text-muted);margin-bottom:3px">
          <span>HEALTH</span><span>${agent.health}%</span>
        </div>
        <div class="progress-bar">
          <div class="progress-fill ${getHealthClass(agent.health)}" style="width:${agent.health}%"></div>
        </div>
      </div>
      <div>
        <div style="display:flex;justify-content:space-between;font-size:9px;color:var(--text-muted);margin-bottom:3px">
          <span>STRESS</span><span>${agent.stress_level}%</span>
        </div>
        <div class="progress-bar">
          <div class="progress-fill" style="width:${agent.stress_level}%;background:linear-gradient(90deg,var(--accent-purple),var(--accent-red))"></div>
        </div>
      </div>
      <div style="margin-top:7px;font-size:9px;color:var(--text-muted)">
        Stance: <span style="color:var(--text-secondary);font-weight:600">${agent.stance}</span>
        &nbsp;|&nbsp; Concessions: <span style="color:var(--accent-yellow)">${agent.concessions_made}</span>
      </div>
    </div>
  `).join('');
}

function getPowerClass(pct) {
  if (pct >= 85) return 'good';
  if (pct >= 55) return 'warn';
  return 'danger';
}

function getHealthClass(health) {
  if (health >= 70) return 'health-good';
  if (health >= 40) return 'health-warn';
  return 'health-danger';
}

// ── Negotiation Log ───────────────────────────────────────────
let logCount = 0;
function appendLog(event) {
  const container = document.getElementById('negotiationLog');
  const severity  = event.severity || 'info';
  const msgType   = event.type || 'info';

  // Remove placeholder
  const placeholder = container.querySelector('[data-placeholder]');
  if (placeholder) placeholder.remove();

  // Trim old entries
  const entries = container.querySelectorAll('.log-entry');
  if (entries.length >= MAX_LOG_ENTRIES) entries[0].remove();

  const div = document.createElement('div');
  div.className = `log-entry ${severity === 'fatal' ? 'fatal' : msgType === 'narrative' ? 'narrative' : severity}`;
  div.textContent = event.message;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  logCount++;
}

function clearLog() {
  const c = document.getElementById('negotiationLog');
  c.innerHTML = '<div data-placeholder style="text-align:center;padding:30px 0;color:var(--text-muted)"><div style="font-size:28px;margin-bottom:8px">📡</div><div style="font-size:12px">Log cleared</div></div>';
  logCount = 0;
}

// ── Simulation Status ─────────────────────────────────────────
function updateSimStatus(status) {
  const dot  = document.getElementById('statusDot');
  const text = document.getElementById('statusText');
  dot.className = `status-dot ${status}`;
  text.textContent = status === 'running' ? 'Running'
                   : status === 'paused'  ? 'Paused'
                   : 'Idle';
  if (status !== 'running') simPaused = false;
}

function resetStats() {
  ['statRound','statSysHealth','statSatisfaction','statFailures','statCritical'].forEach(id => {
    document.getElementById(id).textContent = '—';
  });
  document.getElementById('tickCounter').textContent = 'T:0';
  document.getElementById('progressFill').style.width = '0%';
  document.getElementById('progressPct').textContent = '0%';
  document.getElementById('severityFill').style.width = '0%';
  document.getElementById('severityPct').textContent = '0%';
  document.getElementById('powerAvail').textContent = '—';
  document.getElementById('powerDemand').textContent = '—';
  document.getElementById('powerEff').textContent = '—';
  document.getElementById('agentsList').innerHTML = `
    <div style="text-align:center;padding:40px 0;color:var(--text-muted)">
      <div style="font-size:36px;margin-bottom:10px">🤖</div>
      <div style="font-size:13px">Initializing agents...</div>
    </div>`;
}

// ── End Modal ─────────────────────────────────────────────────
function showEndModal(data) {
  let totalFailures = 0;
  let sysHealth = 0;
  let agentStats = [];

  if (data.agent_outcomes) {
    // Advanced payload
    totalFailures = data.agent_outcomes.reduce((sum, a) => sum + (a.total_failures || 0), 0);
    sysHealth = data.final_metrics?.avg_health ?? 0;
    agentStats = data.agent_outcomes.map(a => ({ id: a.name || a.agent_id, h: a.final_health }));
  } else {
    // Simple payload
    totalFailures = Object.values(data.failure_counts || {}).reduce((a, b) => a + b, 0);
    const avgHealth = Object.values(data.final_health || {});
    sysHealth = avgHealth.length ? Math.round(avgHealth.reduce((a, b) => a + b, 0) / avgHealth.length) : 0;
    agentStats = Object.entries(data.final_health || {}).map(([id, h]) => ({ id, h }));
  }

  document.getElementById('endIcon').textContent    = totalFailures > 2 ? '⚠️' : '✅';
  document.getElementById('endTitle').textContent   = totalFailures > 2 ? 'Crisis Unresolved' : 'Crisis Managed';
  document.getElementById('endMessage').textContent = data.message || 'Simulation complete.';

  const statsHtml = agentStats.map(stat => `
    <div style="display:flex;justify-content:space-between;margin-bottom:4px">
      <span style="color:var(--text-secondary)">${stat.id}</span>
      <span style="color:${stat.h > 60 ? 'var(--accent-green)' : stat.h > 30 ? 'var(--accent-yellow)' : 'var(--accent-red)'}">
        ${stat.h}% health
      </span>
    </div>`).join('');

  document.getElementById('endStats').innerHTML = `
    <div style="font-weight:700;margin-bottom:8px;color:var(--text-primary)">Final Report</div>
    ${statsHtml}
    <div style="border-top:1px solid var(--border);margin-top:8px;padding-top:8px;display:flex;justify-content:space-between">
      <span>System Health</span>
      <span style="font-weight:700;color:var(--accent-cyan)">${sysHealth}%</span>
    </div>
    <div style="display:flex;justify-content:space-between;margin-top:4px">
      <span>Total Failures</span>
      <span style="font-weight:700;color:${totalFailures > 0 ? 'var(--accent-red)' : 'var(--accent-green)'}">${totalFailures}</span>
    </div>`;

  document.getElementById('endModal').classList.add('open');
}

function closeModal() {
  document.getElementById('endModal').classList.remove('open');
}
