App.register('dashboard', async () => {
  App.setTitle('Панель управления');
  const page = document.getElementById('page');
  page.innerHTML = '<div class="empty">Загрузка данных…</div>';

  try {
    const d = await API.get('/api/analytics/dashboard');
    const k = d.kpi;

    const kpis = `
      <div class="cards">
        <div class="card"><div class="label">Всего заявок</div><div class="value">${k.total_orders}</div></div>
        <div class="card"><div class="label">В работе</div><div class="value">${k.open_orders}</div></div>
        <div class="card"><div class="label">Клиентов</div><div class="value">${k.clients}</div></div>
        <div class="card"><div class="label">Мало на складе</div><div class="value" style="color:var(--danger)">${k.low_stock}</div></div>
        <div class="card"><div class="label">Доход (закрытые)</div><div class="value">${App.fmtMoney(k.revenue_total)}</div></div>
      </div>
    `;

    const recentRows = d.recent_orders.map(o => `
      <tr>
        <td><b>${App.escapeHtml(o.order_number)}</b></td>
        <td>${App.escapeHtml(o.client_name)}</td>
        <td>${App.escapeHtml(o.brand)} ${App.escapeHtml(o.model)}</td>
        <td><span class="badge" style="background:${o.color_hex}">${App.escapeHtml(o.status_name)}</span></td>
        <td>${App.fmtDate(o.accepted_at)}</td>
      </tr>
    `).join('');

    const statusBars = d.by_status.map(s => {
      const max = Math.max(1, ...d.by_status.map(x => x.cnt));
      const pct = Math.round(s.cnt * 100 / max);
      return `
        <div style="margin-bottom:10px">
          <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px">
            <span>${App.escapeHtml(s.status_name)}</span><b>${s.cnt}</b>
          </div>
          <div style="height:8px;background:var(--surface-alt);border-radius:4px;overflow:hidden">
            <div style="width:${pct}%;height:100%;background:${s.color_hex}"></div>
          </div>
        </div>
      `;
    }).join('');

    const lowRows = d.low_stock_parts.length
      ? d.low_stock_parts.map(p => `
          <tr>
            <td>${App.escapeHtml(p.name)}</td>
            <td><code>${App.escapeHtml(p.sku)}</code></td>
            <td style="color:var(--danger);font-weight:600">${p.quantity}</td>
            <td>${p.min_quantity}</td>
          </tr>
        `).join('')
      : '<tr><td colspan="4" class="empty">Все остатки в норме</td></tr>';

    page.innerHTML = kpis + `
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h2>Последние заявки</h2></div>
          <table class="data">
            <thead><tr><th>№</th><th>Клиент</th><th>Устройство</th><th>Статус</th><th>Принята</th></tr></thead>
            <tbody>${recentRows || '<tr><td colspan="5" class="empty">Заявок пока нет</td></tr>'}</tbody>
          </table>
        </div>
        <div>
          <div class="panel">
            <div class="panel-header"><h2>Распределение по статусам</h2></div>
            ${statusBars}
          </div>
          <div class="panel">
            <div class="panel-header"><h2>Низкие остатки</h2></div>
            <table class="data">
              <thead><tr><th>Наименование</th><th>SKU</th><th>Остаток</th><th>Минимум</th></tr></thead>
              <tbody>${lowRows}</tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } catch (ex) {
    page.innerHTML = `<div class="error-banner">${ex.message}</div>`;
  }
});
