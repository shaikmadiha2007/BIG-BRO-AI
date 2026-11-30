// Thin client for the BIG BRO backend (same origin: /api/...)
const KEY = 'bigbro_token';
export const getToken = () => localStorage.getItem(KEY) || '';
export const setToken = (t) => (t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY));

async function req(method, path, body) {
  const headers = { 'Content-Type': 'application/json' };
  const t = getToken();
  if (t) headers.Authorization = 'Bearer ' + t;
  const res = await fetch('/api' + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  let data = {};
  try { data = await res.json(); } catch (e) { /* empty body */ }
  if (!res.ok) { const err = new Error(data.error || 'Request failed'); err.status = res.status; throw err; }
  return data;
}

export const api = {
  strings: () => req('GET', '/strings'),
  login: (username, password) => req('POST', '/auth/login', { username, password }),
  me: () => req('GET', '/auth/me'),
  logout: () => req('POST', '/auth/logout'),
  setLanguage: (language) => req('PUT', '/auth/language', { language }),
  scholarships: (q, cat, state) =>
    req('GET', '/scholarships?' + new URLSearchParams({ q: q || '', cat: cat || 'all', state: state || 'all' })),
  tracker: () => req('GET', '/tracker'),
  track: (id) => req('POST', '/tracker', { id }),
  setStatus: (id, status) => req('PUT', '/tracker/' + encodeURIComponent(id), { status }),
  chat: (message, lang) => req('POST', '/chat', { message, lang }),
  history: () => req('GET', '/chat/history'),
};

export async function bigBroAIChat(message, history = []) {
  const response = await fetch(
    "http://127.0.0.1:8000/chat",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        message,
        history
      })
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "AI connection failed");
  }

  return data.reply;
}