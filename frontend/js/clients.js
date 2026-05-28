App.register('clients', async () => {
  App.setTitle('Клиенты');
  App.setActions('<button onclick="ClientsUI.openCreate()">+ Новый клиент</button>');
  const page = document.getElementById('page');
  page.innerHTML = `
    <div class="panel">
      <div class="panel-header">
        <h2>База клиентов</h2>
        <div class="filters"><input id="clSearch" placeholder="Поиск по ФИО, телефону, e-mail..."></div>
      </div>
      <div id="clList"><div class="empty">Загрузка…</div></div>
    </div>
  `;
  document.getElementById('clSearch').addEventListener('input', () => ClientsUI.reload());
  ClientsUI.reload();
});

const ClientsUI = {
  async reload() {
    const q = document.getElementById('clSearch').value.trim();
    const list = await API.get('/api/clients' + (q ? '?q=' + encodeURIComponent(q) : ''));
    const el = document.getElementById('clList');
    if (!list.length) { el.innerHTML = '<div class="empty">Клиентов не найдено</div>'; return; }
    el.innerHTML = `
      <table class="data">
        <thead><tr><th>ФИО / Название</th><th>Телефон</th><th>E-mail</th><th>Адрес</th><th>Добавлен</th><th></th></tr></thead>
        <tbody>${list.map(c => `
          <tr>
            <td><b>${App.escapeHtml(c.full_name)}</b></td>
            <td>${App.escapeHtml(c.phone)}</td>
            <td>${App.escapeHtml(c.email || '—')}</td>
            <td>${App.escapeHtml(c.address || '—')}</td>
            <td>${App.fmtDateOnly(c.created_at)}</td>
            <td class="actions">
              <button class="btn-secondary" onclick="ClientsUI.openEdit(${c.client_id})">Изменить</button>
              <button class="btn-danger" onclick="ClientsUI.del(${c.client_id})">×</button>
            </td>
          </tr>`).join('')}
        </tbody>
      </table>
    `;
  },

  openCreate() {
    ClientsUI._renderForm('Новый клиент', {}, null);
  },

  async openEdit(id) {
    const c = await API.get('/api/clients/' + id);
    ClientsUI._renderForm('Редактирование клиента', c, id);
  },

  _renderForm(title, c, id) {
    openModal(title, `
      <form id="clForm">
        <label class="field"><span>ФИО / Название организации</span>
          <input name="full_name" required value="${App.escapeHtml(c.full_name || '')}"></label>
        <div class="form-row">
          <label class="field"><span>Телефон</span><input name="phone" required value="${App.escapeHtml(c.phone || '')}"></label>
          <label class="field"><span>E-mail</span><input name="email" value="${App.escapeHtml(c.email || '')}"></label>
        </div>
        <label class="field"><span>Адрес</span><input name="address" value="${App.escapeHtml(c.address || '')}"></label>
        <label class="field"><span>Примечания</span><textarea name="notes">${App.escapeHtml(c.notes || '')}</textarea></label>
      </form>
    `, `
      <button class="btn-secondary" onclick="closeModal()">Отмена</button>
      <button onclick="ClientsUI.submit(${id ?? 'null'})">Сохранить</button>
    `);
  },

  async submit(id) {
    const fd = new FormData(document.getElementById('clForm'));
    const data = {
      full_name: fd.get('full_name'),
      phone: fd.get('phone'),
      email: fd.get('email') || null,
      address: fd.get('address') || null,
      notes: fd.get('notes') || null,
    };
    try {
      if (id) await API.put('/api/clients/' + id, data);
      else await API.post('/api/clients', data);
      closeModal();
      ClientsUI.reload();
    } catch (ex) { alert(ex.message); }
  },

  async del(id) {
    if (!confirm('Удалить клиента? Связанные устройства будут также удалены.')) return;
    try {
      await API.del('/api/clients/' + id);
      ClientsUI.reload();
    } catch (ex) { alert(ex.message); }
  },
};
