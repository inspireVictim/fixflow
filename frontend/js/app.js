/* Каркас SPA: маршрутизация хеш-навигацией, общие модальные окна, утилиты */
const App = (() => {
  const views = {};
  function register(name, fn) { views[name] = fn; }

  function init() {
    if (!API.getToken()) { location.href = '/'; return; }
    const user = API.getUser();
    document.getElementById('userBlock').innerHTML = `
      <b>${user.full_name}</b>
      <span class="role">${user.role_name}</span>
      <span class="logout" onclick="App.logout()">Выйти из системы</span>
    `;
    document.querySelectorAll('#nav a').forEach(a => {
      a.addEventListener('click', (e) => {
        e.preventDefault();
        navigate(a.dataset.view);
      });
    });
    const initial = (location.hash || '#dashboard').replace('#', '');
    navigate(initial);
  }

  function navigate(view) {
    if (!views[view]) view = 'dashboard';
    location.hash = '#' + view;
    document.querySelectorAll('#nav a').forEach(a => {
      a.classList.toggle('active', a.dataset.view === view);
    });
    document.getElementById('topbarActions').innerHTML = '';
    views[view]();
  }

  function logout() {
    API.clearAuth();
    location.href = '/';
  }

  function setTitle(t) { document.getElementById('pageTitle').textContent = t; }
  function setActions(html) { document.getElementById('topbarActions').innerHTML = html; }

  function fmtMoney(v) {
    if (v == null) return '—';
    return Number(v).toLocaleString('ru-RU', { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + ' с.';
  }
  function fmtDate(s) {
    if (!s) return '—';
    const d = new Date(s.replace(' ', 'T') + 'Z');
    if (isNaN(d.getTime())) return s;
    return d.toLocaleDateString('ru-RU') + ' ' + d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
  }
  function fmtDateOnly(s) {
    if (!s) return '—';
    const d = new Date(s.replace(' ', 'T') + 'Z');
    if (isNaN(d.getTime())) return s;
    return d.toLocaleDateString('ru-RU');
  }
  function escapeHtml(s) {
    if (s == null) return '';
    return String(s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  return { init, register, navigate, logout, setTitle, setActions,
           fmtMoney, fmtDate, fmtDateOnly, escapeHtml };
})();

/* === Глобальные функции для модального окна === */
function openModal(title, bodyHtml, footerHtml) {
  document.getElementById('modalTitle').textContent = title;
  document.getElementById('modalBody').innerHTML = bodyHtml;
  document.getElementById('modalFooter').innerHTML = footerHtml || '';
  document.getElementById('modal').classList.add('open');
}
function closeModal() {
  document.getElementById('modal').classList.remove('open');
}
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModal(); });
