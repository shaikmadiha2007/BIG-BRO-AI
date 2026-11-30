import { api, getToken, setToken } from './services/api.js';
import { SPEECH_LANGS, LANG_LABELS, STATUS } from './constants/config.js';
import { $, esc, toast, debounce } from './utils/helpers.js';

let lang = 'en';
let strings = {};
let recognition = null;
let listening = false;
let applications = [];
let schList = [];

const t = (k) => (strings[k] && (strings[k][lang] || strings[k].en)) || '';

/* ---------------- auth ---------------- */
async function doLogin() {
  const u = $('username').value.trim();
  if (!u) { alert('Enter username'); return; }
  try {
    const r = await api.login(u, $('password').value);
    setToken(r.token);
    await enterApp(r.user, true);
  } catch (e) { alert('Login failed: ' + e.message); }
}

async function enterApp(user, fresh) {
  lang = user.language || 'en';
  $('langSelect').value = lang;
  $('login').classList.add('hidden');
  $('app').classList.remove('hidden');
  $('userLabel').textContent = 'Hi, ' + user.username;
  $('chat').innerHTML = '';
  await Promise.all([loadTracker(), filterSch(true)]);
  let hist = [];
  try { hist = await api.history(); } catch (e) { /* ignore */ }
  if (hist.length) hist.forEach((m) => addMsg(m.role, m.text));
  else addMsg('ai', t('welcome'));
}

async function logout() {
  try { await api.logout(); } catch (e) { /* ignore */ }
  setToken('');
  location.reload();
}

/* ---------------- language ---------------- */
function changeLang(v) {
  lang = v;
  api.setLanguage(v).catch(() => {});
  addMsg('ai', t('langChanged') + LANG_LABELS[v]);
}

/* ---------------- voice ---------------- */
function toggleMic() {
  if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) { alert(t('notSupported')); return; }
  if (listening) { recognition.stop(); return; }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SR();
  recognition.lang = SPEECH_LANGS[lang];
  recognition.interimResults = false;
  recognition.onstart = () => { listening = true; $('micBtn').textContent = 'Stop'; $('micStatus').textContent = t('listening'); };
  recognition.onend = () => { listening = false; $('micBtn').textContent = 'Start Listening'; $('micStatus').textContent = ''; };
  recognition.onresult = (e) => { const txt = e.results[0][0].transcript; addMsg('user', txt); respond(txt); };
  recognition.onerror = (e) => {
    let m = 'Error: ' + e.error;
    if (e.error === 'not-allowed') m += ' → allow mic & use localhost';
    addMsg('ai', m); listening = false; $('micBtn').textContent = 'Start Listening';
  };
  try { recognition.start(); } catch (err) { addMsg('ai', 'Could not start mic: ' + err.message); }
}
function testMic() {
  if (!navigator.mediaDevices) { addMsg('ai', 'Mic needs localhost/https.'); return; }
  navigator.mediaDevices.getUserMedia({ audio: true })
    .then(() => { $('micStatus').textContent = '✅ Mic permission granted!'; addMsg('ai', 'Mic OK. You can use Start Listening now.'); })
    .catch((err) => { $('micStatus').textContent = '❌ Mic blocked: ' + err.name; addMsg('ai', 'Mic blocked. Use localhost + allow permission in browser (lock icon).'); });
}
function speakText(btn) {
  const txt = decodeURIComponent(btn.getAttribute('data-text'));
  if (!window.speechSynthesis) return;
  const u = new SpeechSynthesisUtterance(txt);
  u.lang = SPEECH_LANGS[lang];
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
}

/* ---------------- chat ---------------- */
function addMsg(role, text) {
  const chat = $('chat');
  const d = document.createElement('div');
  d.className = 'msg ' + role;
  if (role === 'ai') {
    d.innerHTML = esc(text) + '<div class="speakbar"><button class="speak" onclick="speakText(this)" data-text="' + encodeURIComponent(text) + '">🔊 Speak</button></div>';
  } else d.textContent = text;
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
}
function sendText() {
  const v = $('textInput').value.trim();
  if (!v) return;
  $('textInput').value = '';
  addMsg('user', v);
  respond(v);
}
async function respond(q) {
  try {
    const r = await api.chat(q, lang);
    addMsg('ai', r.reply);
  } catch (e) {
    addMsg('ai', 'Server error: ' + e.message);
  }
}

/* ---------------- scholarships ---------------- */
function appliedFor(id) { return applications.find((a) => a.id === id) || null; }

function renderScholarships(list) {
  schList = list;
  const box = $('schList');
  box.innerHTML = '';
  if (!list.length) { box.innerHTML = '<p style="color:var(--muted)">' + esc(t('noResult')) + '</p>'; return; }
  list.forEach((s) => {
    const applied = appliedFor(s.id);
    const d = document.createElement('div');
    d.className = 'sch-item';
    d.innerHTML =
      '<h3>' + esc(s.name) + '</h3>' +
      '<div style="margin:6px 0">' +
        '<span class="badge blue">' + esc(s.state) + '</span> ' +
        '<span class="badge green">' + esc(s.amount) + '</span> ' +
        '<span class="badge warn">Deadline: ' + esc(s.deadline) + '</span> ' +
        (applied ? '<span class="badge purple">Applied: ' + esc(applied.status) + '</span>' : '') +
      '</div>' +
      '<p style="color:var(--muted);font-size:.9rem;margin:6px 0"><strong>Eligibility:</strong> ' + esc(s.eligibility) + '</p>' +
      '<p style="color:var(--muted);font-size:.85rem"><strong>Required Docs:</strong> ' + esc(s.docs.join(', ')) + '</p>' +
      '<div class="row" style="margin-top:10px">' +
        '<button class="apply" onclick="openProcess(\'' + s.id + '\')">📋 View Application Process</button>' +
        '<button onclick="window.open(\'' + s.portal + '\',\'_blank\')">🔗 Open ' + esc(s.portalName) + '</button>' +
        '<button class="secondary" onclick="startApplication(\'' + s.id + '\')">✅ Mark as Applied</button>' +
      '</div>';
    box.appendChild(d);
  });
}

async function filterSch() {
  try {
    const list = await api.scholarships($('schQuery').value.toLowerCase(), $('schFilter').value, $('schState').value);
    renderScholarships(list);
  } catch (e) { toast('Could not load scholarships: ' + e.message); }
}
const filterSchDebounced = debounce(filterSch, 200);

async function openProcess(id) {
  let s = schList.find((x) => x.id === id);
  if (!s) { try { s = await (await fetch('/api/scholarships/' + id)).json(); } catch (e) { return; } }
  const steps = s.steps.map((x) => '<li>' + esc(x) + '</li>').join('');
  const docs = s.docs.map((x) => '<div class="doc-item">📄 ' + esc(x) + '</div>').join('');
  $('modalContent').innerHTML =
    '<h2 style="color:var(--accent)">' + esc(s.name) + '</h2>' +
    '<p style="color:var(--muted);margin-bottom:10px">' + esc(s.eligibility) + '</p>' +
    '<div style="margin:10px 0">' +
      '<span class="badge green">' + esc(s.amount) + '</span> ' +
      '<span class="badge warn">Deadline: ' + esc(s.deadline) + '</span> ' +
      '<span class="badge blue">' + esc(s.state) + '</span>' +
    '</div>' +
    '<h3 style="margin-top:16px;color:var(--accent2)">📋 Required Documents</h3>' +
    '<div class="doc-checklist">' + docs + '</div>' +
    '<h3 style="margin-top:16px;color:var(--accent2)">📝 Step-by-Step Application Process</h3>' +
    '<div class="process-box"><ol>' + steps + '</ol></div>' +
    '<div style="margin-top:16px" class="row">' +
      '<button class="apply" onclick="window.open(\'' + s.portal + '\',\'_blank\')">🔗 Apply on ' + esc(s.portalName) + '</button>' +
      '<button class="secondary" onclick="startApplication(\'' + s.id + '\')">✅ Mark as Applied</button>' +
      '<button class="secondary" onclick="closeModal()">Close</button>' +
    '</div>' +
    '<p class="hint" style="margin-top:10px">⚠️ Always verify on official portal. Never pay fees for "guaranteed" scholarships.</p>';
  $('modal').classList.remove('hidden');
}
function closeModal() { $('modal').classList.add('hidden'); }

/* ---------------- tracker ---------------- */
async function loadTracker() {
  try { applications = await api.tracker(); } catch (e) { applications = []; }
  renderTracker();
}
async function startApplication(id) {
  try {
    const r = await api.track(id);
    applications = r.items;
    renderTracker(); renderScholarships(schList); closeModal();
    addMsg('ai', r.message);
  } catch (e) {
    if (e.status === 409) alert('Already tracked!'); else alert(e.message);
  }
}
async function updateStatus(id, status) {
  try { applications = await api.setStatus(id, status); renderTracker(); renderScholarships(schList); }
  catch (e) { alert(e.message); }
}
function renderTracker() {
  const box = $('trackerList');
  if (!applications.length) {
    box.innerHTML = '<p style="color:var(--muted)">No applications tracked yet. Click "Mark as Applied" on any scholarship.</p>';
    return;
  }
  box.innerHTML = applications.map((a) => {
    const pending = a.status.indexOf('Pending') !== -1;
    const submitted = a.status.indexOf('Submitted') !== -1;
    return '<div class="sch-item">' +
      '<strong>' + esc(a.name) + '</strong>' +
      '<div style="margin:6px 0"><span class="badge purple">' + esc(a.status) + '</span> <span class="badge blue">Applied: ' + esc(a.date) + '</span></div>' +
      '<div class="status-tracker">' +
        '<span class="status-step done">Registered</span>' +
        '<span class="status-step ' + (pending ? 'active' : 'done') + '">Documents</span>' +
        '<span class="status-step ' + (submitted ? 'active' : 'done') + '">Submitted</span>' +
        '<span class="status-step">Verified</span>' +
        '<span class="status-step">Approved</span>' +
      '</div>' +
      '<div class="row" style="margin-top:8px">' +
        '<button class="secondary" onclick="updateStatus(\'' + a.id + '\',\'' + STATUS.docs + '\')">📄 Docs Submitted</button>' +
        '<button class="secondary" onclick="updateStatus(\'' + a.id + '\',\'' + STATUS.submitted + '\')">📤 App Submitted</button>' +
        '<button class="secondary" onclick="updateStatus(\'' + a.id + '\',\'' + STATUS.verifying + '\')">🔍 Under Verification</button>' +
        '<button class="track" onclick="updateStatus(\'' + a.id + '\',\'' + STATUS.approved + '\')">✅ Approved</button>' +
      '</div></div>';
  }).join('');
}

/* ---------------- boot ---------------- */
Object.assign(window, { doLogin, logout, changeLang, toggleMic, testMic, sendText, speakText,
  filterSch: filterSchDebounced, openProcess, closeModal, startApplication, updateStatus });

$('textInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') sendText(); });
$('password').addEventListener('keydown', (e) => { if (e.key === 'Enter') doLogin(); });
$('username').addEventListener('keydown', (e) => { if (e.key === 'Enter') doLogin(); });

(async function init() {
  try { strings = await api.strings(); } catch (e) { toast('Backend not reachable'); }
  if (getToken()) {
    try { await enterApp(await api.me(), false); } catch (e) { setToken(''); }
  }
})();
