/* ── API helpers ─────────────────────────────────────────── */
const API = '/';
let token = localStorage.getItem('pollr_token');
let currentUser = JSON.parse(localStorage.getItem('pollr_user') || 'null');

async function apiFetch(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const res = await fetch(API + path, { ...opts, headers });
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Request failed');
  return data;
}

/* ── Auth ─────────────────────────────────────────────────── */
function saveAuth(resp) {
  token = resp.access_token;
  currentUser = { user_id: resp.user_id, username: resp.username };
  localStorage.setItem('pollr_token', token);
  localStorage.setItem('pollr_user', JSON.stringify(currentUser));
}

function clearAuth() {
  token = null; currentUser = null;
  localStorage.removeItem('pollr_token');
  localStorage.removeItem('pollr_user');
}

document.getElementById('tab-login').addEventListener('click', () => {
  document.getElementById('tab-login').classList.add('active');
  document.getElementById('tab-register').classList.remove('active');
  document.getElementById('login-form').classList.remove('hidden');
  document.getElementById('register-form').classList.add('hidden');
});

document.getElementById('tab-register').addEventListener('click', () => {
  document.getElementById('tab-register').classList.add('active');
  document.getElementById('tab-login').classList.remove('active');
  document.getElementById('register-form').classList.remove('hidden');
  document.getElementById('login-form').classList.add('hidden');
});

document.getElementById('login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const err = document.getElementById('login-error');
  err.classList.add('hidden');
  try {
    const resp = await apiFetch('auth/login', {
      method: 'POST',
      body: JSON.stringify({
        email: document.getElementById('login-email').value,
        password: document.getElementById('login-password').value,
      }),
    });
    saveAuth(resp);
    bootApp();
  } catch (ex) {
    err.textContent = ex.message;
    err.classList.remove('hidden');
  }
});

document.getElementById('register-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const err = document.getElementById('reg-error');
  err.classList.add('hidden');
  try {
    const resp = await apiFetch('auth/register', {
      method: 'POST',
      body: JSON.stringify({
        username: document.getElementById('reg-username').value,
        email: document.getElementById('reg-email').value,
        password: document.getElementById('reg-password').value,
      }),
    });
    saveAuth(resp);
    bootApp();
  } catch (ex) {
    err.textContent = ex.message;
    err.classList.remove('hidden');
  }
});

document.getElementById('logout-btn').addEventListener('click', () => {
  clearAuth();
  document.getElementById('app').classList.add('hidden');
  document.getElementById('navbar').classList.add('hidden');
  document.getElementById('auth-screen').classList.remove('hidden');
});

/* ── Navigation ───────────────────────────────────────────── */
const PAGES = ['dashboard', 'vote', 'create', 'analytics'];

function goTo(page) {
  PAGES.forEach(p => {
    document.getElementById('page-' + p).classList.toggle('active', p === page);
  });
  document.querySelectorAll('.tab').forEach(t => {
    t.classList.toggle('active', t.dataset.page === page);
  });
  if (page === 'dashboard') renderDashboard();
  if (page === 'create') renderCreateForm();
  if (page === 'analytics') renderAnalyticsPage();
}

document.querySelectorAll('.tab').forEach(t => {
  t.addEventListener('click', () => goTo(t.dataset.page));
});
document.getElementById('new-poll-btn').addEventListener('click', () => goTo('create'));
document.getElementById('cancel-create').addEventListener('click', () => goTo('dashboard'));
document.getElementById('back-btn').addEventListener('click', () => goTo('dashboard'));

/* ── Dashboard ────────────────────────────────────────────── */
async function renderDashboard() {
  const polls = await apiFetch('polls').catch(() => []);
  const total = polls.reduce((a, p) => a + (p.total_votes || 0), 0);
  const active = polls.filter(p => p.status === 'active').length;

  document.getElementById('metrics').innerHTML = `
    <div class="metric-card"><div class="metric-label">Total polls</div><div class="metric-value">${polls.length}</div></div>
    <div class="metric-card"><div class="metric-label">Total votes</div><div class="metric-value">${total}</div><div class="metric-delta">↑ live count</div></div>
    <div class="metric-card"><div class="metric-label">Active polls</div><div class="metric-value">${active}</div></div>
    <div class="metric-card"><div class="metric-label">Closed polls</div><div class="metric-value">${polls.length - active}</div></div>
  `;

  document.getElementById('polls-grid').innerHTML = polls.length
    ? polls.map(p => pollCard(p)).join('')
    : '<p style="color:var(--text-muted);font-size:14px">No polls yet — create your first one.</p>';

  document.querySelectorAll('.poll-card').forEach(card => {
    card.addEventListener('click', () => openPoll(card.dataset.id));
  });
}

function pollCard(p) {
  const t = p.total_votes || 0;
  const bars = (p.options || []).map((o, i) => {
    const pct = t ? Math.round((p.vote_counts[i] || 0) / t * 100) : 0;
    return `<div class="mini-bar-row">
      <span class="mini-bar-label">${o}</span>
      <div class="mini-bar-track"><div class="mini-bar-fill" style="width:${pct}%"></div></div>
      <span class="mini-bar-pct">${pct}%</span>
    </div>`;
  }).join('');
  const closes = p.closes_at ? new Date(p.closes_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : '—';
  return `<div class="poll-card" data-id="${p.id}">
    <div class="poll-card-header">
      <div class="poll-title">${p.question}</div>
      <span class="badge ${p.status === 'active' ? 'badge-active' : 'badge-closed'}">${p.status}</span>
    </div>
    <div class="mini-bars">${bars}</div>
    <div class="poll-meta"><span>🗳 ${t} votes</span><span>📅 Closes ${closes}</span></div>
  </div>`;
}

/* ── Vote view ────────────────────────────────────────────── */
let currentPollId = null;
let pendingVote = null;

async function openPoll(id) {
  currentPollId = id;
  goTo('vote');
  await renderVote();
}

async function renderVote() {
  if (!currentPollId) return;
  const [poll, myVote] = await Promise.all([
    apiFetch(`polls/${currentPollId}`),
    apiFetch(`votes/my/${currentPollId}`).catch(() => ({ voted: false })),
  ]);

  const voted = myVote.voted || poll.status === 'closed';
  const t = poll.total_votes || 0;
  const selIdx = myVote.option_index;

  let optHtml = '';
  (poll.options || []).forEach((o, i) => {
    const pct = t ? Math.round((poll.vote_counts[i] || 0) / t * 100) : 0;
    const isSel = selIdx === i;
    if (voted) {
      optHtml += `<div class="option-btn voted ${isSel ? 'selected' : ''}">
        <div class="radio"></div>
        <span class="opt-label">${o}</span>
        <div class="vote-bar-track"><div class="vote-bar-fill" style="width:${pct}%"></div></div>
        <span class="opt-pct">${pct}%</span>
      </div>`;
    } else {
      optHtml += `<button class="option-btn" data-idx="${i}">
        <div class="radio"></div>
        <span class="opt-label">${o}</span>
      </button>`;
    }
  });

  const footer = poll.status === 'closed'
    ? `<p class="voted-note">🔒 This poll is closed</p>`
    : voted
    ? `<p class="voted-note">✓ Your vote was recorded</p>`
    : `<div class="submit-row">
        <button class="btn-primary" id="cast-vote-btn" disabled>Cast vote</button>
        <button class="btn-ghost" onclick="goTo('analytics')">View results →</button>
      </div>`;

  const closes = poll.closes_at ? new Date(poll.closes_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : 'No end date';
  document.getElementById('vote-content').innerHTML = `
    <h2 class="poll-view-title">${poll.question}</h2>
    <div class="poll-view-meta">
      <span>${t} votes</span>
      <span>Closes ${closes}</span>
      <span class="badge ${poll.status === 'active' ? 'badge-active' : 'badge-closed'}">${poll.status}</span>
    </div>
    <div class="options-list">${optHtml}</div>
    ${footer}
  `;

  if (!voted) {
    document.querySelectorAll('.option-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        pendingVote = parseInt(btn.dataset.idx);
        document.querySelectorAll('.option-btn').forEach(b => b.classList.toggle('selected', b === btn));
        document.getElementById('cast-vote-btn').disabled = false;
      });
    });
    const castBtn = document.getElementById('cast-vote-btn');
    if (castBtn) {
      castBtn.addEventListener('click', async () => {
        if (pendingVote === null) return;
        try {
          await apiFetch('votes', { method: 'POST', body: JSON.stringify({ poll_id: currentPollId, option_index: pendingVote }) });
          pendingVote = null;
          showToast('Vote recorded ✓');
          await renderVote();
        } catch (ex) {
          showToast(ex.message);
        }
      });
    }
  }
}

/* ── Create poll ─────────────────────────────────────────── */
let newOptions = ['', ''];

function renderCreateForm() {
  newOptions = ['', ''];
  document.getElementById('c-question').value = '';
  renderOptionFields();
  const d = new Date(); d.setDate(d.getDate() + 7);
  document.getElementById('c-closes').value = d.toISOString().split('T')[0];
}

function renderOptionFields() {
  document.getElementById('options-editor').innerHTML = newOptions.map((o, i) => `
    <div class="option-row">
      <input type="text" placeholder="Option ${i + 1}" value="${o}" data-idx="${i}" class="opt-input" />
      ${newOptions.length > 2 ? `<button type="button" class="remove-opt" data-idx="${i}">×</button>` : ''}
    </div>
  `).join('');
  document.querySelectorAll('.opt-input').forEach(inp => {
    inp.addEventListener('input', () => { newOptions[inp.dataset.idx] = inp.value; });
  });
  document.querySelectorAll('.remove-opt').forEach(btn => {
    btn.addEventListener('click', () => { newOptions.splice(parseInt(btn.dataset.idx), 1); renderOptionFields(); });
  });
}

document.getElementById('add-option-btn').addEventListener('click', () => {
  newOptions.push('');
  renderOptionFields();
});

document.getElementById('create-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const err = document.getElementById('create-error');
  err.classList.add('hidden');
  const question = document.getElementById('c-question').value.trim();
  const options = newOptions.map(o => o.trim()).filter(Boolean);
  if (!question || options.length < 2) {
    err.textContent = 'Add a question and at least 2 options.';
    err.classList.remove('hidden');
    return;
  }
  const closes = document.getElementById('c-closes').value;
  try {
    await apiFetch('polls', {
      method: 'POST',
      body: JSON.stringify({ question, options, visibility: document.getElementById('c-visibility').value, closes_at: closes || null }),
    });
    showToast('Poll published ✓');
    goTo('dashboard');
  } catch (ex) {
    err.textContent = ex.message;
    err.classList.remove('hidden');
  }
});

/* ── Analytics ────────────────────────────────────────────── */
const COLORS = ['#378ADD', '#1D9E75', '#D85A30', '#BA7517', '#534AB7', '#993556'];
let analyticsPolls = [];

async function renderAnalyticsPage() {
  analyticsPolls = await apiFetch('polls').catch(() => []);
  const sel = document.getElementById('analytics-select');
  sel.innerHTML = analyticsPolls.map((p, i) => `<option value="${i}">${p.question.length > 44 ? p.question.slice(0, 44) + '…' : p.question}</option>`).join('');
  sel.onchange = () => renderAnalytics(parseInt(sel.value));
  renderAnalytics(0);
}

function renderAnalytics(idx) {
  const p = analyticsPolls[idx];
  if (!p) return;
  const t = p.total_votes || 0;

  const bars = (p.options || []).map((o, i) => {
    const pct = t ? Math.round((p.vote_counts[i] || 0) / t * 100) : 0;
    const w = Math.max(pct, pct > 0 ? 8 : 0);
    return `<div class="bar-row">
      <span class="bar-name">${o}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${w}%;background:${COLORS[i % COLORS.length]}">${pct > 14 ? pct + '%' : ''}</div></div>
      <span class="bar-count">${p.vote_counts[i] || 0}</span>
    </div>`;
  }).join('');

  // Donut SVG
  const R = 44, cx = 55, cy = 55;
  let off = 0;
  const slices = (p.options || []).map((o, i) => {
    const frac = t ? (p.vote_counts[i] || 0) / t : 0;
    const da = frac * 2 * Math.PI * R;
    const ga = (1 - frac) * 2 * Math.PI * R;
    const s = `<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="${COLORS[i % COLORS.length]}" stroke-width="20" stroke-dasharray="${da} ${ga}" stroke-dashoffset="${-off}" transform="rotate(-90 ${cx} ${cy})" />`;
    off += da;
    return s;
  }).join('');
  const legend = (p.options || []).map((o, i) => {
    const pct = t ? Math.round((p.vote_counts[i] || 0) / t * 100) : 0;
    return `<div class="legend-item"><div class="legend-dot" style="background:${COLORS[i % COLORS.length]}"></div>${o}: <strong>${pct}%</strong></div>`;
  }).join('');

  const activity = [
    { ic: '🗳', tx: `Leading option: "${p.options[(p.vote_counts || []).indexOf(Math.max(...(p.vote_counts || [0])))]}"`, tm: 'live' },
    { ic: '📊', tx: `${t} total votes recorded`, tm: 'live' },
    { ic: '📅', tx: `Poll closes: ${p.closes_at ? new Date(p.closes_at).toLocaleDateString() : 'No end date'}`, tm: '' },
    { ic: '🔒', tx: `Status: ${p.status}`, tm: '' },
  ].map(a => `<div class="activity-item"><div class="activity-icon">${a.ic}</div><span class="activity-text">${a.tx}</span><span class="activity-time">${a.tm}</span></div>`).join('');

  document.getElementById('analytics-grid').innerHTML = `
    <div class="chart-card"><div class="chart-title">Vote distribution</div><div class="bar-rows">${bars}</div></div>
    <div class="chart-card"><div class="chart-title">Share breakdown</div><div class="donut-wrap">
      <svg width="110" height="110" viewBox="0 0 110 110">${slices}
        <text x="55" y="59" text-anchor="middle" font-size="14" font-weight="600" fill="currentColor">${t}</text>
        <text x="55" y="71" text-anchor="middle" font-size="10" fill="#9e9d99">votes</text>
      </svg>
      <div class="donut-legend">${legend}</div>
    </div></div>
    <div class="chart-card full"><div class="chart-title">Poll summary</div><div class="activity-list">${activity}</div></div>
  `;
}

/* ── Toast ────────────────────────────────────────────────── */
let toastTimer;
function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add('hidden'), 2500);
}

/* ── Boot ─────────────────────────────────────────────────── */
function bootApp() {
  document.getElementById('auth-screen').classList.add('hidden');
  document.getElementById('navbar').classList.remove('hidden');
  document.getElementById('app').classList.remove('hidden');
  document.getElementById('nav-username').textContent = currentUser.username;
  document.getElementById('nav-avatar').textContent = currentUser.username.slice(0, 2).toUpperCase();
  goTo('dashboard');
}

if (token && currentUser) {
  bootApp();
}
