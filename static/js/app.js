/* ==========================================================
   app.js — NetWatch Network Monitoring System
   Socket.IO client + Chart.js live dashboard
   ========================================================== */

// ── Clock ────────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  document.getElementById('clock').textContent =
    now.toTimeString().slice(0, 8);
}
setInterval(updateClock, 1000);
updateClock();

// ── Socket.IO Connection ─────────────────────────────────
const socket = io();
const wsStatus = document.getElementById('ws-status');

socket.on('connect', () => {
  wsStatus.className = 'status-badge';
  wsStatus.innerHTML = '<div class="status-dot"></div><span>Connected</span>';
  loadInterfaces();
  loadHostsList();
});

socket.on('disconnect', () => {
  wsStatus.className = 'status-badge offline';
  wsStatus.innerHTML = '<div class="status-dot"></div><span>Disconnected</span>';
});

// ── Chart.js Global Defaults ─────────────────────────────
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family = "'JetBrains Mono', monospace";
Chart.defaults.font.size = 10;

function makeGradient(ctx, color1, color2) {
  const g = ctx.createLinearGradient(0, 0, 0, 200);
  g.addColorStop(0, color1);
  g.addColorStop(1, color2);
  return g;
}

// ── Bandwidth Chart ───────────────────────────────────────
const bwCtx = document.getElementById('bw-chart').getContext('2d');
const bwChart = new Chart(bwCtx, {
  type: 'line',
  data: {
    labels: [],
    datasets: [
      {
        label: 'Download (KB/s)',
        data: [],
        borderColor: '#00d4ff',
        backgroundColor: 'rgba(0,212,255,0.08)',
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.4,
        fill: true
      },
      {
        label: 'Upload (KB/s)',
        data: [],
        borderColor: '#8b5cf6',
        backgroundColor: 'rgba(139,92,246,0.08)',
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.4,
        fill: true
      }
    ]
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: {
      legend: { position: 'top', labels: { boxWidth: 12, padding: 15 } },
      tooltip: { mode: 'index', intersect: false }
    },
    scales: {
      x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { maxTicksLimit: 8 } },
      y: { grid: { color: 'rgba(255,255,255,0.04)' }, beginAtZero: true,
           ticks: { callback: v => v + ' KB/s' } }
    }
  }
});

// ── Ping Latency Chart ────────────────────────────────────
const pingCtx = document.getElementById('ping-chart').getContext('2d');
const PING_COLORS = ['#00d4ff','#10b981','#f59e0b','#ec4899','#8b5cf6','#3b82f6'];
const pingChart = new Chart(pingCtx, {
  type: 'line',
  data: { labels: [], datasets: [] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: {
      legend: { position: 'top', labels: { boxWidth: 12, padding: 12 } },
      tooltip: { mode: 'index', intersect: false }
    },
    scales: {
      x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { maxTicksLimit: 8 } },
      y: { grid: { color: 'rgba(255,255,255,0.04)' }, beginAtZero: true,
           ticks: { callback: v => v + ' ms' }, title: { display: true, text: 'RTT (ms)' } }
    }
  }
});

// ── Quick Ping Chart ──────────────────────────────────────
const qpCtx = document.getElementById('quick-ping-chart').getContext('2d');
const qpChart = new Chart(qpCtx, {
  type: 'bar',
  data: {
    labels: [],
    datasets: [{
      label: 'Latency (ms)',
      data: [],
      backgroundColor: 'rgba(0,212,255,0.25)',
      borderColor: '#00d4ff',
      borderWidth: 1.5,
      borderRadius: 4
    }]
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { color: 'rgba(255,255,255,0.04)' } },
      y: { grid: { color: 'rgba(255,255,255,0.04)' }, beginAtZero: true,
           ticks: { callback: v => v + ' ms' } }
    }
  }
});

// ── Socket Events: Bandwidth ──────────────────────────────
socket.on('bandwidth_update', (data) => {
  const hist = data.history;
  const cur  = data.current;

  // Update charts
  bwChart.data.labels = hist.timestamps;
  bwChart.data.datasets[0].data = hist.download;
  bwChart.data.datasets[1].data = hist.upload;
  bwChart.update('none');

  // Update stat cards
  animateValue('stat-dl', Math.round(cur.download_kbps));
  animateValue('stat-ul', Math.round(cur.upload_kbps));

  const totalKbps = Math.round(cur.download_kbps + cur.upload_kbps);
  document.getElementById('bw-badge').textContent =
    totalKbps < 1024
      ? totalKbps + ' KB/s'
      : (totalKbps / 1024).toFixed(2) + ' MB/s';
});

// ── Socket Events: Ping ───────────────────────────────────
let pingDatasets = {};

socket.on('ping_update', (data) => {
  const results = data.results;
  const history = data.history;

  // Stat cards
  const alive = results.filter(r => r.alive);
  const latencies = alive.map(r => r.latency_ms).filter(l => l !== null);
  const avgLat = latencies.length
    ? Math.round(latencies.reduce((a, b) => a + b, 0) / latencies.length)
    : 0;

  document.getElementById('stat-hosts-up').textContent = alive.length;
  document.getElementById('stat-hosts-sub').textContent = `of ${results.length} monitored`;
  animateValue('stat-avg-latency', avgLat);

  // Ping grid
  renderPingGrid(results);

  // Ping chart — rebuild datasets
  const hosts = Object.keys(history);
  const labels = Array.from({ length: 30 }, (_, i) => i + 1);

  // Match existing datasets
  pingChart.data.labels = labels;
  pingChart.data.datasets = hosts.map((host, i) => ({
    label: host,
    data: history[host].map(v => v ?? null),
    borderColor: PING_COLORS[i % PING_COLORS.length],
    backgroundColor: 'transparent',
    borderWidth: 2,
    pointRadius: 2,
    tension: 0.4,
    spanGaps: true
  }));
  pingChart.update('none');
});

// ── Socket Events: Alerts ─────────────────────────────────
socket.on('alert_update', (data) => {
  renderAlerts(data.alerts);
});

// ── Render: Ping Grid ─────────────────────────────────────
function renderPingGrid(results) {
  const container = document.getElementById('ping-grid');
  container.innerHTML = '';
  results.forEach(r => {
    const latency = r.alive && r.latency_ms !== null
      ? r.latency_ms.toFixed(1) + ' ms'
      : 'Unreachable';
    const highClass = (r.latency_ms && r.latency_ms > 200) ? 'high' : '';
    const downClass = !r.alive ? 'unreachable' : '';
    const dotClass  = r.alive ? '' : 'down';
    container.innerHTML += `
      <div class="ping-item">
        <div>
          <div class="ping-host">${r.host}</div>
        </div>
        <div class="ping-status">
          <div class="ping-dot ${dotClass}"></div>
          <span class="ping-latency ${highClass} ${downClass}">${latency}</span>
        </div>
      </div>`;
  });
}

// ── Render: Alerts ────────────────────────────────────────
function renderAlerts(alerts) {
  const list = document.getElementById('alert-list');
  if (!alerts || alerts.length === 0) {
    list.innerHTML = '<div class="no-alerts">✅ No alerts. System is healthy.</div>';
    return;
  }
  list.innerHTML = alerts.map(a => `
    <div class="alert-item ${a.type}">
      <span>${a.icon || '⚠️'}</span>
      <span class="alert-msg">${a.message}</span>
      <span class="alert-time">${a.time}</span>
    </div>`).join('');
}

function clearAlerts() {
  document.getElementById('alert-list').innerHTML =
    '<div class="no-alerts">✅ Alerts cleared.</div>';
}

// ── Animate stat value ────────────────────────────────────
let statValues = {};
function animateValue(id, newVal) {
  const el = document.getElementById(id);
  if (!el) return;
  const oldVal = statValues[id];
  if (oldVal !== newVal) {
    statValues[id] = newVal;
    el.textContent = newVal;
    el.classList.remove('number-update');
    void el.offsetWidth; // reflow
    el.classList.add('number-update');
  }
}

// ── Tab Switching ─────────────────────────────────────────
function switchTab(e, panelId) {
  const card = e.target.closest('.card');
  card.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  card.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  e.target.classList.add('active');
  document.getElementById(panelId).classList.add('active');

  if (panelId === 'tab-ifaces') loadInterfaces();
}

// ── Interfaces ────────────────────────────────────────────
async function loadInterfaces() {
  const body = document.getElementById('ifaces-body');
  try {
    const res  = await fetch('/api/interfaces');
    const data = await res.json();
    const ifaces = data.interfaces;
    if (!ifaces || ifaces.length === 0) {
      body.innerHTML = '<p style="color:var(--text-muted);font-size:0.8rem">No active interfaces found.</p>';
      return;
    }
    body.innerHTML = ifaces.map(i => `
      <div class="iface-row">
        <div>
          <div class="iface-name">${i.name}</div>
          <div class="iface-ip">${i.ipv4}</div>
        </div>
        <div class="iface-stat">
          ⬆ ${i.bytes_sent_fmt}<br/>⬇ ${i.bytes_recv_fmt}
        </div>
        <div class="iface-stat">
          Pkts: ${i.packets_recv.toLocaleString()}<br/>
          Err: ${i.errin + i.errout}
        </div>
      </div>`).join('');
  } catch (e) {
    body.innerHTML = `<p style="color:var(--accent-red);font-size:0.8rem">Error loading interfaces.</p>`;
  }
}

// ── Managed Hosts ─────────────────────────────────────────
async function loadHostsList() {
  const res  = await fetch('/api/monitored');
  const data = await res.json();
  renderHostsList(data.hosts);
}

function renderHostsList(hosts) {
  const list = document.getElementById('hosts-list');
  list.innerHTML = hosts.map(h => `
    <span class="host-tag">
      ${h}
      <button class="host-tag-remove" onclick="removeHost('${h}')" title="Remove">✕</button>
    </span>`).join('');
}

async function addHost() {
  const input = document.getElementById('add-host-input');
  const host = input.value.trim();
  if (!host) return;
  const res  = await fetch('/api/add_host', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ host })
  });
  const data = await res.json();
  renderHostsList(data.monitored);
  input.value = '';
}

async function removeHost(host) {
  const res  = await fetch('/api/remove_host', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ host })
  });
  const data = await res.json();
  renderHostsList(data.monitored);
}

document.getElementById('add-host-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') addHost();
});

// ── Quick Ping ────────────────────────────────────────────
const qpHistory = { labels: [], data: [] };

async function quickPing() {
  const input = document.getElementById('quick-ping-input');
  const host  = input.value.trim();
  if (!host) return;

  const btn = document.getElementById('quick-ping-btn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span>';

  try {
    const res  = await fetch(`/api/ping?host=${encodeURIComponent(host)}`);
    const data = await res.json();

    const tbody = document.getElementById('quick-ping-tbody');
    document.getElementById('quick-ping-result').style.display = 'block';

    const latency = data.alive && data.latency_ms !== null
      ? data.latency_ms.toFixed(1) + ' ms'
      : '—';
    const pill    = data.alive
      ? '<span class="pill pill-green">● REACHABLE</span>'
      : '<span class="pill pill-red">● UNREACHABLE</span>';
    const time    = new Date(data.timestamp * 1000).toLocaleTimeString();

    tbody.insertAdjacentHTML('afterbegin', `
      <tr>
        <td class="td-host">${data.host}</td>
        <td>${pill}</td>
        <td>${latency}</td>
        <td>${time}</td>
      </tr>`);

    // Update bar chart
    qpHistory.labels.push(new Date().toLocaleTimeString().slice(0,8));
    qpHistory.data.push(data.alive && data.latency_ms ? parseFloat(data.latency_ms.toFixed(1)) : 0);
    if (qpHistory.labels.length > 15) {
      qpHistory.labels.shift();
      qpHistory.data.shift();
    }
    qpChart.data.labels   = qpHistory.labels;
    qpChart.data.datasets[0].data = qpHistory.data;
    qpChart.update();

  } catch (e) {
    alert('Ping request failed: ' + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Ping';
  }
}

document.getElementById('quick-ping-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') quickPing();
});

// ── Port Scanner ──────────────────────────────────────────
async function startScan() {
  const host  = document.getElementById('scan-host-input').value.trim() || '127.0.0.1';
  const ports = document.getElementById('scan-ports-input').value.trim();
  const btn   = document.getElementById('scan-btn');
  const result = document.getElementById('scan-result');

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Scanning…';
  result.innerHTML = `
    <div class="scan-progress">
      🔍 Scanning <strong>${host}</strong>…<br/>
      <small style="color:var(--text-muted)">TCP connect scan in progress. Please wait.</small>
    </div>`;

  const body = { host };
  if (ports) body.ports = ports;

  try {
    const res  = await fetch('/api/scan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    const data = await res.json();

    if (data.error) {
      result.innerHTML = `<div class="scan-progress" style="color:var(--accent-red)">Error: ${data.error}</div>`;
      return;
    }

    const openPorts = data.open_ports;
    result.innerHTML = `
      <div style="margin-bottom:0.6rem;font-size:0.78rem;color:var(--text-muted);font-family:var(--font-mono);">
        🎯 ${data.host} &nbsp;|&nbsp; Scanned: ${data.total_scanned} ports &nbsp;|&nbsp;
        Open: <span style="color:var(--accent-green);font-weight:700">${data.open_count}</span> &nbsp;|&nbsp;
        Time: ${data.elapsed_sec}s
      </div>
      ${openPorts.length === 0
        ? '<div class="scan-progress" style="color:var(--accent-yellow)">No open ports found on scanned range.</div>'
        : `<div class="table-wrap">
            <table>
              <thead><tr><th>Port</th><th>Service</th><th>State</th><th>Banner</th></tr></thead>
              <tbody>
                ${openPorts.map(p => `
                  <tr>
                    <td><span class="pill pill-blue">${p.port}</span></td>
                    <td class="td-host">${p.service}</td>
                    <td><span class="pill pill-green">● open</span></td>
                    <td style="max-width:160px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
                      ${p.banner || '—'}
                    </td>
                  </tr>`).join('')}
              </tbody>
            </table>
          </div>`}`;

  } catch (e) {
    result.innerHTML = `<div class="scan-progress" style="color:var(--accent-red)">Scan failed: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = '🔍 Scan';
  }
}

// ── Host Discovery ────────────────────────────────────────
async function startDiscovery() {
  const subnet  = document.getElementById('discover-subnet').value.trim();
  const btn     = document.getElementById('discover-btn');
  const result  = document.getElementById('discover-result');

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Scanning…';
  result.innerHTML = `
    <div class="scan-progress">
      🌐 Performing ping sweep${subnet ? ' on ' + subnet : ' (auto-detecting subnet)'}…<br/>
      <small style="color:var(--text-muted)">This may take 30–60 seconds.</small>
    </div>`;

  try {
    const body = {};
    if (subnet) body.subnet = subnet;

    const res  = await fetch('/api/discover', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    const data = await res.json();

    if (data.error) {
      result.innerHTML = `<div class="scan-progress" style="color:var(--accent-red)">Error: ${data.error}</div>`;
      return;
    }

    const hosts = data.hosts;
    result.innerHTML = `
      <div class="discover-info">
        🌐 Subnet: ${data.subnet} &nbsp;|&nbsp;
        Scanned: ${data.total_scanned} &nbsp;|&nbsp;
        Live: <span style="color:var(--accent-green);font-weight:700">${data.live_count}</span> &nbsp;|&nbsp;
        Time: ${data.elapsed_sec}s
      </div>
      ${hosts.length === 0
        ? '<div class="scan-progress" style="color:var(--accent-yellow)">No live hosts found. Check your subnet.</div>'
        : `<div class="table-wrap">
            <table>
              <thead><tr><th>IP Address</th><th>Hostname</th><th>Status</th><th>Role</th></tr></thead>
              <tbody>
                ${hosts.map(h => `
                  <tr>
                    <td class="td-host">${h.ip}</td>
                    <td>${h.hostname !== h.ip ? h.hostname : '—'}</td>
                    <td><span class="pill pill-green">● UP</span></td>
                    <td>${h.is_local ? '<span class="pill pill-blue">This Machine</span>' : '—'}</td>
                  </tr>`).join('')}
              </tbody>
            </table>
          </div>`}`;

  } catch (e) {
    result.innerHTML = `<div class="scan-progress" style="color:var(--accent-red)">Discovery failed: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = '🔎 Discover';
  }
}
