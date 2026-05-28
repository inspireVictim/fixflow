/* FixFlow API client — обёртка над Fetch API с поддержкой JWT-токена */
const API = (() => {
  const TOKEN_KEY = 'fixflow_token';
  const USER_KEY  = 'fixflow_user';

  function getToken() { return localStorage.getItem(TOKEN_KEY); }
  function setToken(t) { localStorage.setItem(TOKEN_KEY, t); }
  function clearAuth() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }
  function setUser(u) { localStorage.setItem(USER_KEY, JSON.stringify(u)); }
  function getUser() {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  }

  async function request(method, url, body) {
    const headers = { 'Content-Type': 'application/json' };
    const token = getToken();
    if (token) headers['Authorization'] = 'Bearer ' + token;

    const opts = { method, headers };
    if (body !== undefined && body !== null) opts.body = JSON.stringify(body);

    const res = await fetch(url, opts);
    if (res.status === 401) {
      clearAuth();
      if (!location.pathname.endsWith('/') && !location.pathname.endsWith('index.html')) {
        location.href = '/';
      }
      throw new Error('Сессия истекла');
    }
    if (!res.ok) {
      let detail = 'Ошибка запроса';
      try { detail = (await res.json()).detail || detail; } catch (_) {}
      throw new Error(detail);
    }
    if (res.status === 204) return null;
    return res.json();
  }

  async function login(username, password) {
    const form = new URLSearchParams();
    form.append('username', username);
    form.append('password', password);
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form.toString()
    });
    if (!res.ok) {
      const j = await res.json().catch(() => ({}));
      throw new Error(j.detail || 'Неверный логин или пароль');
    }
    const data = await res.json();
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  }

  return {
    getToken, setToken, clearAuth, getUser, setUser, login,
    get:    (u)    => request('GET',    u),
    post:   (u, b) => request('POST',   u, b),
    put:    (u, b) => request('PUT',    u, b),
    del:    (u)    => request('DELETE', u)
  };
})();
