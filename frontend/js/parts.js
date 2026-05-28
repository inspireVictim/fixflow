App.register('parts', async () => {
  App.setTitle('Склад запчастей');
  App.setActions('<button onclick="PartsUI.openCreate()">+ Новая позиция</button>');
  const page = document.getElementById('page');
  page.innerHTML = `
    <div class="panel">
      <div class="panel-header">
        <h2>Номенклатура склада</h2>
        <div class="filters">
          <input id="pSearch" placeholder="Поиск по SKU или наименованию...">
          <label style="font-size:13px;display:flex;align-items:center;gap:6px">
            <input type="checkbox" id="pLow" style="width:auto"> только низкий остаток
          </label>
        </div>
      </div>
      <div id="pList"><div class="empty">Загрузка…</div></div>
    </div>
  `;
  document.getElementById('pSearch').addEventListener('input', () => PartsUI.reload());
  document.getElementById('pLow').addEventListener('change', () => PartsUI.reload());
  PartsUI.reload();
});

const PartsUI = {
  async reload() {
    const q = document.getElementById('pSearch').value.trim();
    const low = document.getElementById('pLow').checked;
    const params = new URLSearchParams();
    if (q) params.set('q', q);
    if (low) params.set('low_stock', 'true');
    const list = await API.get('/api/parts?' + params.toString());
    const el = document.getElementById('pList');
    if (!list.length) { el.innerHTML = '<div class="empty">Позиций не найдено</div>'; return; }
    el.innerHTML = `
      <table class="data">
        <thead><tr>
          <th>SKU</th><th>Наименование</th><th>Категория</th><th>Поставщик</th>
          <th>Цена</th><th>Остаток</th><th>Мин.</th><th></th>
        </tr></thead>
        <tbody>${list.map(p => {
          const low = p.quantity <= p.min_quantity;
          return `<tr>
            <td><code>${App.escapeHtml(p.sku)}</code></td>
            <td>${App.escapeHtml(p.name)}</td>
            <td>${App.escapeHtml(p.category_name)}</td>
            <td>${App.escapeHtml(p.supplier_name || '—')}</td>
            <td>${App.fmtMoney(p.price)}</td>
            <td style="${low ? 'color:var(--danger);font-weight:600' : ''}">${p.quantity}</td>
            <td>${p.min_quantity}</td>
            <td class="actions">
              <button class="btn-secondary" onclick="PartsUI.openStock(${p.part_id})">±</button>
              <button class="btn-secondary" onclick="PartsUI.openEdit(${p.part_id})">Изм.</button>
              <button class="btn-danger" onclick="PartsUI.del(${p.part_id})">×</button>
            </td>
          </tr>`;
        }).join('')}</tbody>
      </table>
    `;
  },

  async openCreate() {
    const [cats, suppliers] = await Promise.all([
      API.get('/api/parts/meta/categories'),
      API.get('/api/parts/meta/suppliers'),
    ]);
    PartsUI._renderForm('Новая складская позиция', {}, null, cats, suppliers);
  },

  async openEdit(id) {
    const [list, cats, suppliers] = await Promise.all([
      API.get('/api/parts'),
      API.get('/api/parts/meta/categories'),
      API.get('/api/parts/meta/suppliers'),
    ]);
    const p = list.find(x => x.part_id === id);
    PartsUI._renderForm('Редактирование запчасти', p, id, cats, suppliers);
  },

  _renderForm(title, p, id, cats, suppliers) {
    const catOpts = cats.map(c =>
      `<option value="${c.category_id}" ${p.category_id===c.category_id?'selected':''}>${App.escapeHtml(c.category_name)}</option>`).join('');
    const supOpts = '<option value="">— не указан —</option>' +
      suppliers.map(s => `<option value="${s.supplier_id}" ${p.supplier_id===s.supplier_id?'selected':''}>${App.escapeHtml(s.name)}</option>`).join('');
    openModal(title, `
      <form id="pForm">
        <div class="form-row">
          <label class="field"><span>SKU (артикул)</span><input name="sku" required value="${App.escapeHtml(p.sku||'')}"></label>
          <label class="field"><span>Наименование</span><input name="name" required value="${App.escapeHtml(p.name||'')}"></label>
        </div>
        <div class="form-row">
          <label class="field"><span>Категория</span><select name="category_id" required>${catOpts}</select></label>
          <label class="field"><span>Поставщик</span><select name="supplier_id">${supOpts}</select></label>
        </div>
        <div class="form-row cols-3">
          <label class="field"><span>Цена (с.)</span><input type="number" step="0.01" min="0" name="price" required value="${p.price||0}"></label>
          <label class="field"><span>Остаток</span><input type="number" min="0" name="quantity" required value="${p.quantity||0}"></label>
          <label class="field"><span>Мин. остаток</span><input type="number" min="0" name="min_quantity" required value="${p.min_quantity||1}"></label>
        </div>
      </form>
    `, `
      <button class="btn-secondary" onclick="closeModal()">Отмена</button>
      <button onclick="PartsUI.submit(${id ?? 'null'})">Сохранить</button>
    `);
  },

  async submit(id) {
    const fd = new FormData(document.getElementById('pForm'));
    const data = {
      sku: fd.get('sku'),
      name: fd.get('name'),
      category_id: Number(fd.get('category_id')),
      supplier_id: fd.get('supplier_id') ? Number(fd.get('supplier_id')) : null,
      price: Number(fd.get('price')),
      quantity: Number(fd.get('quantity')),
      min_quantity: Number(fd.get('min_quantity')),
    };
    try {
      if (id) await API.put('/api/parts/' + id, data);
      else await API.post('/api/parts', data);
      closeModal();
      PartsUI.reload();
    } catch (ex) { alert(ex.message); }
  },

  openStock(id) {
    openModal('Корректировка остатка', `
      <form id="stockForm">
        <label class="field"><span>Изменение количества (+ поступление / − списание)</span>
          <input type="number" name="delta" required></label>
        <label class="field"><span>Комментарий</span>
          <input name="comment" placeholder="например: поступление от поставщика"></label>
      </form>
    `, `
      <button class="btn-secondary" onclick="closeModal()">Отмена</button>
      <button onclick="PartsUI.submitStock(${id})">Применить</button>
    `);
  },

  async submitStock(id) {
    const fd = new FormData(document.getElementById('stockForm'));
    try {
      await API.post(`/api/parts/${id}/stock`, {
        delta: Number(fd.get('delta')),
        comment: fd.get('comment') || null,
      });
      closeModal();
      PartsUI.reload();
    } catch (ex) { alert(ex.message); }
  },

  async del(id) {
    if (!confirm('Удалить позицию со склада?')) return;
    try {
      await API.del('/api/parts/' + id);
      PartsUI.reload();
    } catch (ex) { alert(ex.message); }
  },
};
