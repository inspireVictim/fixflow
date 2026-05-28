App.register('orders', async () => {
  App.setTitle('Заявки на ремонт');
  App.setActions('<button onclick="OrdersUI.openCreate()">+ Новая заявка</button>');
  const page = document.getElementById('page');
  page.innerHTML = `
    <div class="panel">
      <div class="panel-header">
        <h2>Список заявок</h2>
        <div class="filters">
          <input id="ordSearch" placeholder="Поиск по номеру, клиенту, модели...">
          <select id="ordStatus"><option value="">Все статусы</option></select>
        </div>
      </div>
      <div id="ordersList"><div class="empty">Загрузка…</div></div>
    </div>
  `;

  const statuses = await API.get('/api/orders/meta/statuses');
  const statusSelect = document.getElementById('ordStatus');
  statuses.forEach(s => {
    statusSelect.insertAdjacentHTML('beforeend',
      `<option value="${s.status_code}">${App.escapeHtml(s.status_name)}</option>`);
  });

  OrdersUI._statuses = statuses;

  document.getElementById('ordSearch').addEventListener('input', () => OrdersUI.reload());
  statusSelect.addEventListener('change', () => OrdersUI.reload());
  OrdersUI.reload();
});

const OrdersUI = {
  _statuses: [],

  async reload() {
    const q = document.getElementById('ordSearch').value.trim();
    const status = document.getElementById('ordStatus').value;
    const params = new URLSearchParams();
    if (q) params.set('q', q);
    if (status) params.set('status', status);
    const orders = await API.get('/api/orders?' + params.toString());
    const el = document.getElementById('ordersList');
    if (!orders.length) { el.innerHTML = '<div class="empty">Заявок не найдено</div>'; return; }
    el.innerHTML = `
      <table class="data">
        <thead><tr>
          <th>№</th><th>Клиент</th><th>Устройство</th><th>Неисправность</th>
          <th>Мастер</th><th>Статус</th><th>Сумма</th><th>Принята</th><th></th>
        </tr></thead>
        <tbody>${orders.map(o => `
          <tr>
            <td><b>${App.escapeHtml(o.order_number)}</b></td>
            <td>${App.escapeHtml(o.client_name)}<br><small style="color:var(--text-muted)">${App.escapeHtml(o.client_phone)}</small></td>
            <td>${App.escapeHtml(o.brand)} ${App.escapeHtml(o.model)}<br><small style="color:var(--text-muted)">${App.escapeHtml(o.device_type)}</small></td>
            <td style="max-width:240px">${App.escapeHtml(o.declared_defect)}</td>
            <td>${App.escapeHtml(o.master_name || '—')}</td>
            <td><span class="badge" style="background:${o.color_hex}">${App.escapeHtml(o.status_name)}</span></td>
            <td>${App.fmtMoney(o.total_cost)}</td>
            <td>${App.fmtDateOnly(o.accepted_at)}</td>
            <td class="actions"><button class="btn-secondary" onclick="OrdersUI.openDetail(${o.order_id})">Открыть</button></td>
          </tr>`).join('')}
        </tbody>
      </table>
    `;
  },

  async openCreate() {
    const [clients, deviceTypes, masters] = await Promise.all([
      API.get('/api/clients'),
      API.get('/api/orders/meta/device-types'),
      API.get('/api/orders/meta/masters'),
    ]);
    const clientOpts = clients.map(c =>
      `<option value="${c.client_id}">${App.escapeHtml(c.full_name)} — ${App.escapeHtml(c.phone)}</option>`).join('');
    const typeOpts = deviceTypes.map(d =>
      `<option value="${d.device_type_id}">${App.escapeHtml(d.type_name)}</option>`).join('');
    const masterOpts = '<option value="">— не назначен —</option>' +
      masters.map(m => `<option value="${m.user_id}">${App.escapeHtml(m.full_name)}</option>`).join('');

    openModal('Новая заявка на ремонт', `
      <form id="orderForm">
        <label class="field"><span>Клиент</span>
          <select name="client_id" required>${clientOpts}</select>
        </label>
        <div class="section-title">Устройство</div>
        <div class="form-row cols-3">
          <label class="field"><span>Тип</span><select name="device_type_id" required>${typeOpts}</select></label>
          <label class="field"><span>Производитель</span><input name="brand" required></label>
          <label class="field"><span>Модель</span><input name="model" required></label>
        </div>
        <div class="form-row">
          <label class="field"><span>Серийный номер</span><input name="serial_number"></label>
          <label class="field"><span>Аксессуары</span><input name="accessories"></label>
        </div>
        <label class="field"><span>Заявленная неисправность</span>
          <textarea name="declared_defect" required></textarea>
        </label>
        <div class="form-row">
          <label class="field"><span>Мастер</span><select name="master_id">${masterOpts}</select></label>
          <label class="field"><span>Плановая дата готовности</span><input type="date" name="expected_end_date"></label>
        </div>
        <label class="field"><span>Стоимость работ (с.)</span>
          <input type="number" min="0" step="50" name="labor_cost" value="0">
        </label>
      </form>
    `, `
      <button class="btn-secondary" onclick="closeModal()">Отмена</button>
      <button onclick="OrdersUI.submitCreate()">Создать заявку</button>
    `);
  },

  async submitCreate() {
    const form = document.getElementById('orderForm');
    const fd = new FormData(form);
    const data = {
      client_id: Number(fd.get('client_id')),
      device_type_id: Number(fd.get('device_type_id')),
      brand: fd.get('brand'),
      model: fd.get('model'),
      serial_number: fd.get('serial_number') || null,
      accessories: fd.get('accessories') || null,
      declared_defect: fd.get('declared_defect'),
      master_id: fd.get('master_id') ? Number(fd.get('master_id')) : null,
      expected_end_date: fd.get('expected_end_date') || null,
      labor_cost: Number(fd.get('labor_cost') || 0),
    };
    try {
      await API.post('/api/orders', data);
      closeModal();
      OrdersUI.reload();
    } catch (ex) { alert(ex.message); }
  },

  async openDetail(orderId) {
    const o = await API.get('/api/orders/' + orderId);
    const partsRows = o.parts.length
      ? o.parts.map(p => `
        <tr>
          <td>${App.escapeHtml(p.name)}</td>
          <td><code>${App.escapeHtml(p.sku)}</code></td>
          <td>${p.quantity}</td>
          <td>${App.fmtMoney(p.unit_price)}</td>
          <td>${App.fmtMoney(p.quantity * p.unit_price)}</td>
          <td class="actions"><button class="btn-danger" onclick="OrdersUI.removePart(${orderId},${p.order_part_id})">Убрать</button></td>
        </tr>`).join('')
      : '<tr><td colspan="6" class="empty">Запчасти не списаны</td></tr>';

    const historyRows = o.history.map(h => `
      <li>
        <div class="when">${App.fmtDate(h.changed_at)} · ${App.escapeHtml(h.user_name)}</div>
        <b><span class="badge" style="background:${h.color_hex}">${App.escapeHtml(h.status_name)}</span></b>
        ${h.comment ? '<div>' + App.escapeHtml(h.comment) + '</div>' : ''}
      </li>
    `).join('');

    const statusOpts = OrdersUI._statuses
      .map(s => `<option value="${s.status_id}" ${s.status_id === o.status_id ? 'selected' : ''}>${App.escapeHtml(s.status_name)}</option>`).join('');

    openModal(`Заявка ${o.order_number}`, `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:12px">
        <div><b>Клиент:</b> ${App.escapeHtml(o.client_name)}<br><small>${App.escapeHtml(o.client_phone)}</small></div>
        <div><b>Устройство:</b> ${App.escapeHtml(o.brand)} ${App.escapeHtml(o.model)}<br><small>${App.escapeHtml(o.device_type)}, SN: ${App.escapeHtml(o.serial_number || '—')}</small></div>
        <div><b>Принял:</b> ${App.escapeHtml(o.accepted_by_name)}<br><small>${App.fmtDate(o.accepted_at)}</small></div>
        <div><b>Мастер:</b> ${App.escapeHtml(o.master_name || '—')}</div>
      </div>
      <div><b>Неисправность:</b> ${App.escapeHtml(o.declared_defect)}</div>
      ${o.diagnosis ? `<div style="margin-top:6px"><b>Диагностика:</b> ${App.escapeHtml(o.diagnosis)}</div>` : ''}
      ${o.work_description ? `<div style="margin-top:6px"><b>Выполненные работы:</b> ${App.escapeHtml(o.work_description)}</div>` : ''}

      <div class="section-title">Изменить статус</div>
      <div style="display:flex;gap:8px;align-items:flex-end">
        <label class="field" style="flex:1;margin:0"><span>Новый статус</span>
          <select id="newStatus">${statusOpts}</select>
        </label>
        <label class="field" style="flex:2;margin:0"><span>Комментарий</span>
          <input id="statusComment" placeholder="например: диагностика завершена">
        </label>
        <button onclick="OrdersUI.changeStatus(${orderId})">Сохранить</button>
      </div>

      <div class="section-title">Использованные запчасти · Итого: ${App.fmtMoney(o.total_cost)}</div>
      <table class="data">
        <thead><tr><th>Наименование</th><th>SKU</th><th>Кол-во</th><th>Цена</th><th>Сумма</th><th></th></tr></thead>
        <tbody>${partsRows}</tbody>
      </table>
      <div style="margin-top:10px;display:flex;gap:8px">
        <button class="btn-secondary" onclick="OrdersUI.openAddPart(${orderId})">+ Добавить запчасть</button>
        <button class="btn-secondary" onclick="OrdersUI.openEditOrder(${orderId})">Дополнить (диагноз/работы)</button>
      </div>

      <div class="section-title">История изменений</div>
      <ul class="timeline">${historyRows || '<li class="empty">История пуста</li>'}</ul>
    `, '<button class="btn-secondary" onclick="closeModal()">Закрыть</button>');
  },

  async changeStatus(orderId) {
    const status_id = Number(document.getElementById('newStatus').value);
    const comment = document.getElementById('statusComment').value || null;
    try {
      await API.post(`/api/orders/${orderId}/status`, { status_id, comment });
      closeModal();
      OrdersUI.reload();
    } catch (ex) { alert(ex.message); }
  },

  async openAddPart(orderId) {
    const parts = await API.get('/api/parts');
    const opts = parts.map(p =>
      `<option value="${p.part_id}">${App.escapeHtml(p.name)} — остаток: ${p.quantity}, ${App.fmtMoney(p.price)}</option>`).join('');
    openModal('Добавление запчасти к заявке', `
      <form id="addPartForm">
        <label class="field"><span>Запчасть</span><select name="part_id" required>${opts}</select></label>
        <label class="field"><span>Количество</span><input type="number" name="quantity" min="1" value="1" required></label>
      </form>
    `, `
      <button class="btn-secondary" onclick="OrdersUI.openDetail(${orderId})">Назад</button>
      <button onclick="OrdersUI.submitAddPart(${orderId})">Списать со склада</button>
    `);
  },

  async submitAddPart(orderId) {
    const fd = new FormData(document.getElementById('addPartForm'));
    try {
      await API.post(`/api/orders/${orderId}/parts`, {
        part_id: Number(fd.get('part_id')),
        quantity: Number(fd.get('quantity')),
      });
      OrdersUI.openDetail(orderId);
    } catch (ex) { alert(ex.message); }
  },

  async removePart(orderId, opId) {
    if (!confirm('Вернуть запчасть на склад и убрать из заявки?')) return;
    try {
      await API.del(`/api/orders/${orderId}/parts/${opId}`);
      OrdersUI.openDetail(orderId);
    } catch (ex) { alert(ex.message); }
  },

  async openEditOrder(orderId) {
    const o = await API.get('/api/orders/' + orderId);
    openModal(`Дополнить заявку ${o.order_number}`, `
      <form id="editOrderForm">
        <label class="field"><span>Диагноз</span><textarea name="diagnosis">${App.escapeHtml(o.diagnosis || '')}</textarea></label>
        <label class="field"><span>Выполненные работы</span><textarea name="work_description">${App.escapeHtml(o.work_description || '')}</textarea></label>
        <label class="field"><span>Стоимость работ (с.)</span><input type="number" step="50" name="labor_cost" value="${o.labor_cost || 0}"></label>
      </form>
    `, `
      <button class="btn-secondary" onclick="OrdersUI.openDetail(${orderId})">Назад</button>
      <button onclick="OrdersUI.submitEdit(${orderId})">Сохранить</button>
    `);
  },

  async submitEdit(orderId) {
    const fd = new FormData(document.getElementById('editOrderForm'));
    try {
      await API.put('/api/orders/' + orderId, {
        diagnosis: fd.get('diagnosis') || null,
        work_description: fd.get('work_description') || null,
        labor_cost: Number(fd.get('labor_cost') || 0),
      });
      OrdersUI.openDetail(orderId);
    } catch (ex) { alert(ex.message); }
  },
};
