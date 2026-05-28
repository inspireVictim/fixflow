App.register('analytics', async () => {
  App.setTitle('Аналитика и журналы');
  App.setActions('');
  const page = document.getElementById('page');
  page.innerHTML = '<div class="empty">Загрузка…</div>';

  const [dash, logs] = await Promise.all([
    API.get('/api/analytics/dashboard'),
    API.get('/api/analytics/logs?limit=80').catch(() => []),
  ]);

  const max = Math.max(1, ...dash.by_status.map(x => x.cnt));
  const chart = dash.by_status.map(s => {
    const pct = Math.round(s.cnt * 100 / max);
    return `
      <div style="margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;margin-bottom:4px">
          <span>${App.escapeHtml(s.status_name)}</span><b>${s.cnt}</b>
        </div>
        <div style="height:12px;background:var(--surface-alt);border-radius:6px;overflow:hidden">
          <div style="width:${pct}%;height:100%;background:${s.color_hex}"></div>
        </div>
      </div>`;
  }).join('');

  const isAdmin = (API.getUser().role_code === 'admin');
  const logsRows = isAdmin && logs.length
    ? logs.map(l => `
        <tr>
          <td>${App.fmtDate(l.created_at)}</td>
          <td>${App.escapeHtml(l.user_name || 'система')}</td>
          <td><code>${App.escapeHtml(l.action)}</code></td>
          <td>${App.escapeHtml(l.entity)} ${l.entity_id ? '#' + l.entity_id : ''}</td>
          <td>${App.escapeHtml(l.details || '')}</td>
        </tr>`).join('')
    : `<tr><td colspan="5" class="empty">${isAdmin ? 'Записей нет' : 'Доступно только администратору'}</td></tr>`;

  page.innerHTML = `
    <div class="grid-2">
      <div class="panel">
        <div class="panel-header"><h2>Загрузка по статусам</h2></div>
        ${chart}
      </div>
      <div class="panel">
        <div class="panel-header"><h2>Ключевые показатели</h2></div>
        <table class="data">
          <tr><th>Всего заявок</th><td><b>${dash.kpi.total_orders}</b></td></tr>
          <tr><th>В работе</th><td><b>${dash.kpi.open_orders}</b></td></tr>
          <tr><th>Клиентов</th><td><b>${dash.kpi.clients}</b></td></tr>
          <tr><th>Низкие остатки</th><td><b>${dash.kpi.low_stock}</b></td></tr>
          <tr><th>Доход (закрытые)</th><td><b>${App.fmtMoney(dash.kpi.revenue_total)}</b></td></tr>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="panel-header"><h2>Журнал действий пользователей</h2></div>
      <table class="data">
        <thead><tr><th>Время</th><th>Пользователь</th><th>Действие</th><th>Объект</th><th>Подробности</th></tr></thead>
        <tbody>${logsRows}</tbody>
      </table>
    </div>
  `;
});
