document.addEventListener('DOMContentLoaded', () => {
  if (API.getToken()) {
    location.href = '/app';
    return;
  }
  const form = document.getElementById('loginForm');
  const err  = document.getElementById('loginError');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    err.style.display = 'none';
    const fd = new FormData(form);
    try {
      await API.login(fd.get('username'), fd.get('password'));
      location.href = '/app';
    } catch (ex) {
      err.textContent = ex.message;
      err.style.display = 'block';
    }
  });
});
