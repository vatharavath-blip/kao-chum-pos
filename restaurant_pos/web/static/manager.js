(function () {
  const state = {
    user: null,
    store: { restaurant_name: 'ផ្ទះគោជុំ (Kao Chum BBQ)', tax_rate: 0, exchange_rate: 4100 },
    activeTab: 'orders',
    orderStatusFilter: 'all',
    kitchenFilter: 'all',
    orders: [],
    knownPendingIds: new Set(),
    firstOrderLoad: true,
    categories: [],
    foods: [],
    checkoutOrder: null,
    checkoutMethod: 'Cash',
  };

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatKhr(val) {
    return `${Math.round(Number(val) || 0).toLocaleString('en-US')}៛`;
  }

  function formatUsd(val) {
    const rate = state.store.exchange_rate || 4100;
    return `$${((Number(val) || 0) / rate).toFixed(2)}`;
  }

  function showToast(msg, type = 'success') {
    const c = document.getElementById('toastContainer');
    const el = document.createElement('div');
    el.className = `toast ${type === 'error' ? 'error' : type === 'warning' ? 'warning' : ''}`;
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 3400);
  }

  function playAlertTone() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(880, ctx.currentTime);
      gain.gain.setValueAtTime(0.08, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.28);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.28);
    } catch (e) {}
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    if (res.status === 401) {
      window.location.href = '/?next=/manager';
      throw new Error('Unauthorized');
    }
    if (res.status === 403) {
      window.location.href = '/staff';
      throw new Error('Forbidden');
    }
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Request failed');
    return data;
  }

  function initTheme() {
    const saved = localStorage.getItem('pos_theme') || 'dark';
    document.documentElement.setAttribute('data-theme', saved);
    const btn = document.getElementById('themeBtn');
    btn.textContent = saved === 'dark' ? '☀️' : '🌙';
    btn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('pos_theme', next);
      btn.textContent = next === 'dark' ? '☀️' : '🌙';
    });
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll('.nav-btn[data-tab]').forEach((b) => {
      b.classList.toggle('active', b.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-panel').forEach((p) => {
      p.classList.toggle('hidden', p.id !== `tab-${tabName}`);
    });
    document.getElementById('sidebar').classList.remove('mobile-open');

    const titles = {
      orders: 'ទិន្នន័យកុម្ម៉ង់ (Live Customer Orders)',
      dashboard: 'ទំព័រដើម (Dashboard Analytics)',
      menu: 'គ្រប់គ្រងមុខម្ហូប (Menu & Categories)',
      tables: 'គ្រប់គ្រងតុភ្ញៀវ (Tables)',
      inventory: 'គ្រប់គ្រងស្តុក (Inventory)',
      reports: 'របាយការណ៍លក់ (Sales Reports)',
      users: 'គ្រប់គ្រងបុគ្គលិក (Staff Users)',
      settings: 'ការកំណត់ប្រព័ន្ធ (Settings)',
    };
    document.getElementById('pageTitle').textContent = titles[tabName] || tabName;

    if (tabName === 'orders') loadOrders();
    else if (tabName === 'dashboard') loadDashboard();
    else if (tabName === 'menu') loadMenu();
    else if (tabName === 'tables') loadTables();
    else if (tabName === 'inventory') loadInventory();
    else if (tabName === 'reports') loadReports();
    else if (tabName === 'users') loadUsers();
    else if (tabName === 'settings') loadSettings();
  }

  async function init() {
    const [meRes, storeRes] = await Promise.all([
      api('/api/me'),
      fetch('/api/store-info').then(r => r.json()),
    ]);
    state.user = meRes.user;
    if (!['admin', 'manager'].includes(state.user.role)) {
      window.location.href = '/staff';
      return;
    }
    state.store = storeRes;
    document.getElementById('storeTitle').textContent = state.store.restaurant_name;
    document.getElementById('managerBadge').textContent = `${state.user.full_name} (${state.user.role})`;

    if (state.user.role !== 'admin') {
      document.getElementById('navUsersBtn').classList.add('hidden');
      document.getElementById('navSettingsBtn').classList.add('hidden');
    }

    const today = new Date().toISOString().slice(0, 10);
    document.getElementById('repStart').value = today.slice(0, 8) + '01';
    document.getElementById('repEnd').value = today;

    await loadOrders();
  }

  // ==========================================================
  // TAB 1: LIVE ORDERS
  // ==========================================================
  async function loadOrders() {
    try {
      const search = document.getElementById('orderSearchInput').value.trim();
      const params = new URLSearchParams({
        status: state.orderStatusFilter,
        kitchen_status: state.kitchenFilter,
        search,
        limit: '120',
      });
      const [ordRes, dashRes] = await Promise.all([
        api(`/api/manager/orders?${params.toString()}`),
        api('/api/manager/dashboard'),
      ]);

      state.orders = ordRes.orders || [];
      const pendingStats = ordRes.pending_stats || { pending_count: 0, pending_total: 0 };
      const stats = dashRes.stats || { today_revenue: 0, today_orders: 0 };

      document.getElementById('ordPendingCount').textContent = pendingStats.pending_count;
      document.getElementById('ordPendingTotal').textContent = `${formatKhr(pendingStats.pending_total)} (${formatUsd(pendingStats.pending_total)})`;
      document.getElementById('ordTodayRev').textContent = formatKhr(stats.today_revenue);
      document.getElementById('ordTodayCount').textContent = `${stats.today_orders} orders today`;

      const navBadge = document.getElementById('pendingNavBadge');
      if (pendingStats.pending_count > 0) {
        navBadge.textContent = pendingStats.pending_count;
        navBadge.classList.remove('hidden');
      } else {
        navBadge.classList.add('hidden');
      }

      // Detect newly arrived pending orders
      const currentPendingIds = new Set(state.orders.filter(o => o.status === 'pending').map(o => o.id));
      if (!state.firstOrderLoad) {
        for (const id of currentPendingIds) {
          if (!state.knownPendingIds.has(id)) {
            const found = state.orders.find(o => o.id === id);
            playAlertTone();
            showToast(`🔔 កុម្ម៉ង់ថ្មីពីតុ ${found ? found.table_number : ''}! (${found ? found.order_number : ''})`);
            break;
          }
        }
      }
      state.knownPendingIds = currentPendingIds;
      state.firstOrderLoad = false;

      renderOrdersGrid();
    } catch (e) {
      // keep silent during polling if temporary
    }
  }

  function renderOrdersGrid() {
    const grid = document.getElementById('ordersGrid');
    grid.innerHTML = '';

    if (state.orders.length === 0) {
      grid.innerHTML = '<div class="card" style="grid-column:1/-1; text-align:center; color:var(--text-muted); padding:32px;">មិនមានទិន្នន័យកុម្ម៉ង់ទេ (No orders found)</div>';
      return;
    }

    state.orders.forEach((o) => {
      const card = document.createElement('div');
      card.className = `order-card ${o.status === 'pending' ? 'is-pending' : ''}`;

      const statusBadge = o.status === 'pending'
        ? '<span class="badge badge-pending">រង់ចាំទូទាត់ (Pending)</span>'
        : o.status === 'cancelled'
          ? '<span class="badge badge-cancelled">បដិសេធ (Cancelled)</span>'
          : `<span class="badge badge-completed">រួចរាល់ (${escapeHtml(o.payment_method)})</span>`;

      const kitchenBadgeClass = `badge-${(o.kitchen_status || 'NEW').toLowerCase()}`;
      const itemsHtml = (o.items || []).map((it) => `
        <div class="order-item-line">
          <span><b>${it.quantity}×</b> ${escapeHtml(it.food_name)}</span>
          <span>${formatKhr(it.total_price)}</span>
        </div>
      `).join('');

      const kitchenPills = ['NEW', 'COOKING', 'READY', 'SERVED'].map((st) => `
        <button type="button" class="k-pill ${o.kitchen_status === st ? 'active' : ''}" data-k="${st}">${st}</button>
      `).join('');

      card.innerHTML = `
        <div class="order-card-head">
          <div>
            <div style="font-size:17px; font-weight:800;">តុ ${escapeHtml(o.table_number)} <span class="badge badge-source">${escapeHtml(o.order_source || 'desktop')}</span></div>
            <div style="font-size:12px; color:var(--text-muted);">${escapeHtml(o.order_number)} • ${escapeHtml((o.order_date || '').slice(0, 16))}</div>
            <div style="font-size:12px; color:var(--text-muted);">បុគ្គលិក: <b>${escapeHtml(o.cashier_name)}</b></div>
          </div>
          <div style="display:flex; flex-direction:column; align-items:flex-end; gap:4px;">
            ${statusBadge}
            <span class="badge ${kitchenBadgeClass}">🍳 ${escapeHtml(o.kitchen_status)}</span>
          </div>
        </div>
        ${o.note ? `<div style="font-size:12px; color:var(--warning); background:rgba(255,159,67,0.12); padding:6px 10px; border-radius:8px;">📝 ចំណាំ: ${escapeHtml(o.note)}</div>` : ''}
        <div class="order-items-box">${itemsHtml || '<div style="color:var(--text-muted)">No items</div>'}</div>
        <div class="sum-row">
          <span style="color:var(--text-muted);">សរុប (Total):</span>
          <div style="text-align:right;">
            <div style="font-size:18px; font-weight:800; color:var(--primary);">${formatKhr(o.grand_total)}</div>
            <div style="font-size:11px; color:var(--text-muted);">${formatUsd(o.grand_total)}</div>
          </div>
        </div>
        ${o.status !== 'cancelled' ? `<div class="kitchen-pills">${kitchenPills}</div>` : ''}
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:4px;">
          ${o.status === 'pending' ? `<button class="btn btn-success btn-sm" data-act="checkout" style="flex:1;" type="button">💳 គិតលុយ (Pay)</button>` : ''}
          <button class="btn btn-sm" data-act="receipt" type="button">🖨️ វិក្កយបត្រ</button>
          ${o.status !== 'cancelled' ? `<button class="btn btn-outline-danger btn-sm" data-act="cancel" type="button">🗑️ បដិសេធ</button>` : ''}
        </div>
      `;

      card.querySelectorAll('.k-pill').forEach((btn) => {
        btn.addEventListener('click', async () => {
          try {
            await api(`/api/manager/orders/${o.id}/kitchen-status`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ kitchen_status: btn.dataset.k }),
            });
            showToast(`Updated ${o.order_number} -> ${btn.dataset.k}`);
            loadOrders();
          } catch (e) { showToast(e.message, 'error'); }
        });
      });

      const payBtn = card.querySelector('[data-act="checkout"]');
      if (payBtn) payBtn.addEventListener('click', () => openCheckoutModal(o));

      card.querySelector('[data-act="receipt"]').addEventListener('click', () => {
        window.open(`/api/manager/orders/${o.id}/receipt`, '_blank');
      });

      const cancelBtn = card.querySelector('[data-act="cancel"]');
      if (cancelBtn) {
        cancelBtn.addEventListener('click', async () => {
          if (!confirm(`តើអ្នកពិតជាចង់បដិសេធកុម្ម៉ង់ ${o.order_number} មែនទេ?`)) return;
          try {
            await api(`/api/manager/orders/${o.id}/cancel`, { method: 'POST' });
            showToast('បានបដិសេធកុម្ម៉ង់ និងស្តារស្តុកឡើងវិញ!');
            loadOrders();
          } catch (e) { showToast(e.message, 'error'); }
        });
      }

      grid.appendChild(card);
    });
  }

  function openCheckoutModal(order) {
    state.checkoutOrder = order;
    state.checkoutMethod = 'Cash';
    document.getElementById('chkOrderNum').textContent = `${order.order_number} (តុ ${order.table_number})`;
    document.getElementById('chkSubtotal').textContent = formatKhr(order.subtotal);
    document.getElementById('chkDiscount').value = 0;
    document.getElementById('chkTax').value = state.store.tax_rate || 0;
    document.getElementById('chkCashKhr').value = '';
    document.getElementById('chkCashUsd').value = '';
    updateCheckoutMethodUI();
    recalcCheckout();
    document.getElementById('checkoutModal').classList.remove('hidden');
  }

  function updateCheckoutMethodUI() {
    document.querySelectorAll('.chk-method-btn').forEach((b) => {
      b.classList.toggle('btn-primary', b.dataset.method === state.checkoutMethod);
    });
    document.getElementById('chkCashBox').classList.toggle('hidden', state.checkoutMethod !== 'Cash');
  }

  function recalcCheckout() {
    if (!state.checkoutOrder) return 0;
    const sub = Number(state.checkoutOrder.subtotal) || 0;
    const discPct = Math.max(0, Math.min(100, Number(document.getElementById('chkDiscount').value) || 0));
    const taxPct = Math.max(0, Number(document.getElementById('chkTax').value) || 0);
    const afterDisc = sub * (1 - discPct / 100);
    const grand = afterDisc + afterDisc * (taxPct / 100);

    document.getElementById('chkGrand').textContent = formatKhr(grand);
    document.getElementById('chkUsd').textContent = formatUsd(grand);

    const rate = state.store.exchange_rate || 4100;
    const khrIn = Number(document.getElementById('chkCashKhr').value) || 0;
    const usdIn = Number(document.getElementById('chkCashUsd').value) || 0;
    const received = khrIn + usdIn * rate;
    const change = Math.max(0, received - grand);
    document.getElementById('chkChange').textContent = `${formatKhr(change)} (${formatUsd(change)})`;
    return grand;
  }

  // ==========================================================
  // TAB 2: DASHBOARD
  // ==========================================================
  async function loadDashboard() {
    const data = await api('/api/manager/dashboard');
    const st = data.stats || {};
    const pst = data.pending_stats || {};
    document.getElementById('dashRev').textContent = formatKhr(st.today_revenue);
    document.getElementById('dashRevUsd').textContent = `សមមូល ${formatUsd(st.today_revenue)}`;
    document.getElementById('dashPending').textContent = pst.pending_count || 0;
    document.getElementById('dashPendingVal').textContent = formatKhr(pst.pending_total || 0);
    document.getElementById('dashOrd').textContent = st.today_orders || 0;
    document.getElementById('dashTables').textContent = st.today_customers || 0;

    renderSvgChart(data.chart_data || []);

    const tbody = document.getElementById('bestSellersBody');
    const best = data.best_sellers || [];
    tbody.innerHTML = best.length
      ? best.map(b => `<tr><td>${escapeHtml(b.food_name)}</td><td><b>${b.total_qty}</b></td><td>${formatKhr(b.total_revenue)}</td></tr>`).join('')
      : '<tr><td colspan="3" style="text-align:center;color:var(--text-muted);">មិនទាន់មានទិន្នន័យ</td></tr>';
  }

  function renderSvgChart(items) {
    const host = document.getElementById('dashChart');
    if (!items.length) {
      host.innerHTML = '<div style="height:100%;display:flex;align-items:center;justify-content:center;color:var(--text-muted);">មិនទាន់មានទិន្នន័យលក់ទេ</div>';
      return;
    }
    const w = 640, h = 220, padL = 64, padR = 20, padT = 18, padB = 34;
    const cw = w - padL - padR, ch = h - padT - padB;
    const maxVal = Math.max(1000, ...items.map(i => Number(i.val) || 0));
    const barW = Math.min(48, (cw / items.length) * 0.55);

    const bars = items.map((d, idx) => {
      const v = Number(d.val) || 0;
      const bh = (v / maxVal) * ch;
      const cx = padL + (idx + 0.5) * (cw / items.length);
      const x = cx - barW / 2;
      const y = padT + ch - bh;
      return `
        <rect x="${x}" y="${y}" width="${barW}" height="${bh}" rx="6" fill="#FF7A00" opacity="0.9"></rect>
        <text x="${cx}" y="${Math.max(12, y - 5)}" text-anchor="middle" font-size="10" fill="currentColor">${Math.round(v/1000)}k</text>
        <text x="${cx}" y="${h - 10}" text-anchor="middle" font-size="10" fill="#94A3B8">${escapeHtml((d.label || '').slice(5))}</text>
      `;
    }).join('');

    host.innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:100%;">
        <line x1="${padL}" y1="${padT + ch}" x2="${w - padR}" y2="${padT + ch}" stroke="#334155" stroke-width="1"/>
        ${bars}
      </svg>
    `;
  }

  // ==========================================================
  // TAB 3: MENU & CATEGORIES
  // ==========================================================
  async function loadMenu() {
    const [catsRes, foodsRes] = await Promise.all([
      api('/api/categories'),
      api('/api/foods'),
    ]);
    state.categories = catsRes.categories || [];
    state.foods = foodsRes.foods || [];

    const catSel = document.getElementById('menuCatFilter');
    const prev = catSel.value;
    catSel.innerHTML = '<option value="">ប្រភេទ: ទាំងអស់</option>' +
      state.categories.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');
    if (prev) catSel.value = prev;

    renderMenuTable();
  }

  function renderMenuTable() {
    const q = document.getElementById('menuSearchInput').value.trim().toLowerCase();
    const cid = document.getElementById('menuCatFilter').value;
    const rows = state.foods.filter(f => {
      if (cid && String(f.category_id) !== cid) return false;
      if (q && !f.name.toLowerCase().includes(q)) return false;
      return true;
    });

    const tbody = document.getElementById('menuTableBody');
    tbody.innerHTML = rows.map(f => `
      <tr>
        <td>#${f.id}</td>
        <td>${f.image_url ? `<img src="${escapeHtml(f.image_url)}" style="width:40px;height:40px;object-fit:cover;border-radius:8px;">` : '🍽️'}</td>
        <td><b>${escapeHtml(f.name)}</b></td>
        <td>${escapeHtml(f.category_name)}</td>
        <td>${formatKhr(f.price)}</td>
        <td>${f.stock_quantity === -1 ? 'គ្មានដែនកំណត់' : f.stock_quantity}</td>
        <td><span class="badge ${f.status === 'available' ? 'badge-completed' : 'badge-cancelled'}">${f.status === 'available' ? 'Available' : 'Unavailable'}</span></td>
        <td style="white-space:nowrap;">
          <button class="btn btn-sm" data-edit-food="${f.id}" type="button">✏️</button>
          <button class="btn btn-sm btn-outline-danger" data-del-food="${f.id}" type="button">🗑️</button>
        </td>
      </tr>
    `).join('');

    tbody.querySelectorAll('[data-edit-food]').forEach(b => {
      b.addEventListener('click', () => {
        const food = state.foods.find(x => x.id === Number(b.dataset.editFood));
        if (food) openFoodModal(food);
      });
    });
    tbody.querySelectorAll('[data-del-food]').forEach(b => {
      b.addEventListener('click', async () => {
        if (!confirm('លុបមុខម្ហូបនេះ?')) return;
        await api(`/api/manager/foods/${b.dataset.delFood}`, { method: 'DELETE' });
        showToast('បានលុបមុខម្ហូប!');
        loadMenu();
      });
    });
  }

  function openCategoryModal() {
    document.getElementById('formModalTitle').textContent = 'បន្ថែមប្រភេទម្ហូប (Add Category)';
    document.getElementById('formModalBody').innerHTML = `
      <form id="catForm">
        <div class="form-group">
          <label class="form-label">ឈ្មោះប្រភេទ</label>
          <input id="catNameIn" class="input" type="text" required />
        </div>
        <div class="form-group">
          <label class="form-label">ពណ៌នា</label>
          <input id="catDescIn" class="input" type="text" />
        </div>
        <button class="btn btn-primary" type="submit" style="width:100%;">រក្សាទុក</button>
      </form>
    `;
    document.getElementById('formModal').classList.remove('hidden');
    document.getElementById('catForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      await api('/api/manager/categories', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: document.getElementById('catNameIn').value.trim(),
          description: document.getElementById('catDescIn').value.trim(),
        }),
      });
      document.getElementById('formModal').classList.add('hidden');
      showToast('បន្ថែមប្រភេទម្ហូបជោគជ័យ!');
      loadMenu();
    });
  }

  function openFoodModal(food = null) {
    document.getElementById('formModalTitle').textContent = food ? 'កែប្រែមុខម្ហូប (Edit Food)' : 'បន្ថែមមុខម្ហូបថ្មី (Add Food)';
    const catOpts = state.categories.map(c =>
      `<option value="${c.id}" ${food && food.category_id === c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`
    ).join('');

    document.getElementById('formModalBody').innerHTML = `
      <form id="foodForm">
        <div class="form-group">
          <label class="form-label">ប្រភេទ (Category)</label>
          <select id="fCat" class="select">${catOpts}</select>
        </div>
        <div class="form-group">
          <label class="form-label">ឈ្មោះម្ហូប (Food Name)</label>
          <input id="fName" class="input" type="text" value="${escapeHtml(food ? food.name : '')}" required />
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <div class="form-group">
            <label class="form-label">តម្លៃ (KHR ៛)</label>
            <input id="fPrice" class="input" type="number" min="0" value="${food ? food.price : 15000}" required />
          </div>
          <div class="form-group">
            <label class="form-label">ស្តុក (-1 = គ្មានដែនកំណត់)</label>
            <input id="fStock" class="input" type="number" value="${food ? food.stock_quantity : -1}" />
          </div>
        </div>
        <div class="form-group">
          <label class="form-label">ស្ថានភាព (Status)</label>
          <select id="fStatus" class="select">
            <option value="available" ${!food || food.status === 'available' ? 'selected' : ''}>Available</option>
            <option value="unavailable" ${food && food.status === 'unavailable' ? 'selected' : ''}>Unavailable</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">រូបភាព (Upload Photo - Optional)</label>
          <input id="fImageFile" class="input" type="file" accept="image/*" />
        </div>
        <button class="btn btn-primary" type="submit" style="width:100%;">💾 រក្សាទុក</button>
      </form>
    `;
    document.getElementById('formModal').classList.remove('hidden');

    let uploadedDataUrl = null;
    document.getElementById('fImageFile').addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => { uploadedDataUrl = reader.result; };
      reader.readAsDataURL(file);
    });

    document.getElementById('foodForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        category_id: Number(document.getElementById('fCat').value),
        name: document.getElementById('fName').value.trim(),
        price: Number(document.getElementById('fPrice').value),
        stock_quantity: Number(document.getElementById('fStock').value),
        status: document.getElementById('fStatus').value,
      };
      if (uploadedDataUrl) payload.image_data = uploadedDataUrl;

      if (food) {
        await api(`/api/manager/foods/${food.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        showToast('បានកែប្រែមុខម្ហូប!');
      } else {
        await api('/api/manager/foods', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        showToast('បានបន្ថែមមុខម្ហូបថ្មី!');
      }
      document.getElementById('formModal').classList.add('hidden');
      loadMenu();
    });
  }

  // ==========================================================
  // TAB 4: TABLES
  // ==========================================================
  async function loadTables() {
    const res = await api('/api/tables');
    const grid = document.getElementById('tablesManagerGrid');
    grid.innerHTML = (res.tables || []).map(t => `
      <div class="kpi-card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <b style="font-size:18px;">តុ ${escapeHtml(t.name)}</b>
          ${t.pending_count > 0 ? `<span class="badge badge-pending">មានភ្ញៀវ (${t.pending_count})</span>` : '<span class="badge badge-completed">ទំនេរ</span>'}
        </div>
        <div class="kpi-sub" style="margin:8px 0;">កំពុងរង់ចាំ៖ ${formatKhr(t.pending_total)}</div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-sm" data-ren-table="${t.id}" data-name="${escapeHtml(t.name)}" type="button">✏️ ប្តូរឈ្មោះ</button>
          <button class="btn btn-sm btn-outline-danger" data-del-table="${t.id}" type="button">🗑️ លុប</button>
        </div>
      </div>
    `).join('');

    grid.querySelectorAll('[data-ren-table]').forEach(b => {
      b.addEventListener('click', async () => {
        const name = prompt('បញ្ចូលឈ្មោះតុថ្មី:', b.dataset.name);
        if (!name || !name.trim()) return;
        await api(`/api/manager/tables/${b.dataset.renTable}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: name.trim() }),
        });
        showToast('ប្តូរឈ្មោះតុជោគជ័យ!');
        loadTables();
      });
    });

    grid.querySelectorAll('[data-del-table]').forEach(b => {
      b.addEventListener('click', async () => {
        if (!confirm('លុបតុនេះ?')) return;
        await api(`/api/manager/tables/${b.dataset.delTable}`, { method: 'DELETE' });
        showToast('បានលុបតុ!');
        loadTables();
      });
    });
  }

  // ==========================================================
  // TAB 5: INVENTORY
  // ==========================================================
  async function loadInventory() {
    const res = await api('/api/manager/inventory');
    const items = res.items || [];
    let capital = 0;
    const tbody = document.getElementById('invTableBody');
    tbody.innerHTML = items.map(i => {
      const cap = i.quantity * i.purchase_price;
      capital += cap;
      return `
        <tr>
          <td>#${i.id}</td>
          <td><b>${escapeHtml(i.name)}</b></td>
          <td>${escapeHtml(i.category)}</td>
          <td>${i.quantity}</td>
          <td>${formatKhr(i.purchase_price)}</td>
          <td>${formatKhr(i.selling_price)}</td>
          <td>${formatKhr(cap)}</td>
          <td style="white-space:nowrap;">
            <button class="btn btn-sm" data-edit-inv="${i.id}" type="button">✏️</button>
            <button class="btn btn-sm btn-outline-danger" data-del-inv="${i.id}" type="button">🗑️</button>
          </td>
        </tr>
      `;
    }).join('');
    document.getElementById('invTotalCapital').textContent = formatKhr(capital);

    tbody.querySelectorAll('[data-edit-inv]').forEach(b => {
      b.addEventListener('click', () => {
        const it = items.find(x => x.id === Number(b.dataset.editInv));
        if (it) openInventoryModal(it);
      });
    });
    tbody.querySelectorAll('[data-del-inv]').forEach(b => {
      b.addEventListener('click', async () => {
        if (!confirm('លុបស្តុកនេះ?')) return;
        await api(`/api/manager/inventory/${b.dataset.delInv}`, { method: 'DELETE' });
        showToast('បានលុបស្តុក!');
        loadInventory();
      });
    });
  }

  function openInventoryModal(item = null) {
    document.getElementById('formModalTitle').textContent = item ? 'កែប្រែស្តុក' : 'បន្ថែមស្តុក';
    const cats = ['សាច់', 'បន្លែរ', 'គ្រឿងទេស', 'ភេសជ្ជៈ', '+ផ្សេង'];
    document.getElementById('formModalBody').innerHTML = `
      <form id="invForm">
        <div class="form-group">
          <label class="form-label">ឈ្មោះទំនិញ</label>
          <input id="invName" class="input" type="text" value="${escapeHtml(item ? item.name : '')}" required />
        </div>
        <div class="form-group">
          <label class="form-label">ប្រភេទ</label>
          <select id="invCat" class="select">${cats.map(c => `<option ${item && item.category === c ? 'selected' : ''}>${c}</option>`).join('')}</select>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:8px;">
          <div class="form-group"><label class="form-label">ចំនួន</label><input id="invQty" class="input" type="number" step="0.1" value="${item ? item.quantity : 0}" /></div>
          <div class="form-group"><label class="form-label">តម្លៃទិញ</label><input id="invBuy" class="input" type="number" value="${item ? item.purchase_price : 0}" /></div>
          <div class="form-group"><label class="form-label">តម្លៃលក់</label><input id="invSell" class="input" type="number" value="${item ? item.selling_price : 0}" /></div>
        </div>
        <button class="btn btn-primary" type="submit" style="width:100%;">💾 រក្សាទុក</button>
      </form>
    `;
    document.getElementById('formModal').classList.remove('hidden');
    document.getElementById('invForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        name: document.getElementById('invName').value.trim(),
        category: document.getElementById('invCat').value,
        quantity: Number(document.getElementById('invQty').value),
        purchase_price: Number(document.getElementById('invBuy').value),
        selling_price: Number(document.getElementById('invSell').value),
      };
      if (item) {
        await api(`/api/manager/inventory/${item.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
      } else {
        await api('/api/manager/inventory', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
      }
      document.getElementById('formModal').classList.add('hidden');
      showToast('រក្សាទុកស្តុកជោគជ័យ!');
      loadInventory();
    });
  }

  // ==========================================================
  // TAB 6: REPORTS
  // ==========================================================
  async function loadReports() {
    const start = document.getElementById('repStart').value;
    const end = document.getElementById('repEnd').value;
    const res = await api(`/api/manager/orders?start_date=${encodeURIComponent(start)}&end_date=${encodeURIComponent(end)}&limit=500`);
    const orders = res.orders || [];
    const completed = orders.filter(o => o.status === 'completed');
    const rev = completed.reduce((acc, o) => acc + (Number(o.grand_total) || 0), 0);
    const avg = completed.length ? rev / completed.length : 0;

    document.getElementById('repTotalRev').textContent = formatKhr(rev);
    document.getElementById('repTotalOrd').textContent = completed.length;
    document.getElementById('repAvg').textContent = formatKhr(avg);

    document.getElementById('repTableBody').innerHTML = orders.map(o => `
      <tr>
        <td><b>${escapeHtml(o.order_number)}</b></td>
        <td>${escapeHtml((o.order_date || '').slice(0, 16))}</td>
        <td>តុ ${escapeHtml(o.table_number)}</td>
        <td>${escapeHtml(o.cashier_name)}</td>
        <td>${escapeHtml(o.payment_method)}</td>
        <td><span class="badge badge-${escapeHtml(o.status)}">${escapeHtml(o.status)}</span></td>
        <td><b>${formatKhr(o.grand_total)}</b></td>
        <td><a class="btn btn-sm" href="/api/manager/orders/${o.id}/receipt" target="_blank" style="text-decoration:none;">🖨️</a></td>
      </tr>
    `).join('');
  }

  // ==========================================================
  // TAB 7: USERS (Admin)
  // ==========================================================
  async function loadUsers() {
    if (state.user.role !== 'admin') return;
    const res = await api('/api/manager/users');
    const users = res.users || [];
    const tbody = document.getElementById('usersTableBody');
    tbody.innerHTML = users.map(u => `
      <tr>
        <td>#${u.id}</td>
        <td><b>${escapeHtml(u.username)}</b></td>
        <td>${escapeHtml(u.full_name)}</td>
        <td>${escapeHtml(u.department)}</td>
        <td>${formatKhr(u.salary)}</td>
        <td>${escapeHtml(u.role)}</td>
        <td><span class="badge ${u.status === 'active' ? 'badge-completed' : 'badge-cancelled'}">${escapeHtml(u.status)}</span></td>
        <td style="white-space:nowrap;">
          <button class="btn btn-sm" data-pw-user="${u.id}" type="button">🔑</button>
          ${u.id !== state.user.id ? `<button class="btn btn-sm btn-outline-danger" data-del-user="${u.id}" type="button">🗑️</button>` : ''}
        </td>
      </tr>
    `).join('');

    tbody.querySelectorAll('[data-pw-user]').forEach(b => {
      b.addEventListener('click', async () => {
        const pw = prompt('បញ្ចូលលេខសម្ងាត់ថ្មី (New Password):');
        if (!pw) return;
        await api(`/api/manager/users/${b.dataset.pwUser}/password`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ password: pw }),
        });
        showToast('បានប្តូរលេខសម្ងាត់ជោគជ័យ!');
      });
    });

    tbody.querySelectorAll('[data-del-user]').forEach(b => {
      b.addEventListener('click', async () => {
        if (!confirm('លុបគណនីនេះ?')) return;
        await api(`/api/manager/users/${b.dataset.delUser}`, { method: 'DELETE' });
        showToast('បានលុបគណនី!');
        loadUsers();
      });
    });
  }

  function openUserModal() {
    document.getElementById('formModalTitle').textContent = 'បន្ថែមគណនីបុគ្គលិកថ្មី (Add Staff Account)';
    document.getElementById('formModalBody').innerHTML = `
      <form id="userForm">
        <div class="form-group"><label class="form-label">Username</label><input id="uName" class="input" required /></div>
        <div class="form-group"><label class="form-label">Password</label><input id="uPass" class="input" type="password" required /></div>
        <div class="form-group"><label class="form-label">Full Name</label><input id="uFull" class="input" required /></div>
        <div class="form-group">
          <label class="form-label">Role</label>
          <select id="uRole" class="select">
            <option value="cashier">បុគ្គលិក / Cashier (Staff Tablet)</option>
            <option value="manager">អ្នកគ្រប់គ្រង / Manager</option>
            <option value="admin">អភិបាល / Admin</option>
          </select>
        </div>
        <button class="btn btn-primary" type="submit" style="width:100%;">បង្កើតគណនី</button>
      </form>
    `;
    document.getElementById('formModal').classList.remove('hidden');
    document.getElementById('userForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      await api('/api/manager/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: document.getElementById('uName').value.trim(),
          password: document.getElementById('uPass').value,
          full_name: document.getElementById('uFull').value.trim(),
          role: document.getElementById('uRole').value,
        }),
      });
      document.getElementById('formModal').classList.add('hidden');
      showToast('បង្កើតគណនីថ្មីជោគជ័យ!');
      loadUsers();
    });
  }

  // ==========================================================
  // TAB 8: SETTINGS
  // ==========================================================
  async function loadSettings() {
    const res = await api('/api/manager/settings');
    const s = res.settings || {};
    document.getElementById('setStoreName').value = s.restaurant_name || '';
    document.getElementById('setPhone').value = s.restaurant_phone || '';
    document.getElementById('setAddress').value = s.restaurant_address || '';
    document.getElementById('setVat').value = s.tax_rate || 0;
    document.getElementById('setRate').value = s.exchange_rate || 4100;
  }

  function bindEvents() {
    document.querySelectorAll('.nav-btn[data-tab]').forEach((b) => {
      b.addEventListener('click', () => switchTab(b.dataset.tab));
    });
    document.getElementById('mobileMenuBtn').addEventListener('click', () => {
      document.getElementById('sidebar').classList.toggle('mobile-open');
    });
    document.getElementById('logoutBtn').addEventListener('click', async () => {
      await fetch('/api/logout', { method: 'POST' });
      window.location.href = '/';
    });

    document.querySelectorAll('#orderStatusFilters .cat-pill').forEach((b) => {
      b.addEventListener('click', () => {
        document.querySelectorAll('#orderStatusFilters .cat-pill').forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        state.orderStatusFilter = b.dataset.status;
        loadOrders();
      });
    });
    document.getElementById('kitchenFilterSelect').addEventListener('change', (e) => {
      state.kitchenFilter = e.target.value;
      loadOrders();
    });
    document.getElementById('orderSearchInput').addEventListener('input', loadOrders);
    document.getElementById('refreshOrdersBtn').addEventListener('click', loadOrders);

    // Checkout Modal
    document.getElementById('closeCheckoutModal').addEventListener('click', () => {
      document.getElementById('checkoutModal').classList.add('hidden');
    });
    document.querySelectorAll('.chk-method-btn').forEach((b) => {
      b.addEventListener('click', () => {
        state.checkoutMethod = b.dataset.method;
        updateCheckoutMethodUI();
      });
    });
    ['chkDiscount', 'chkTax', 'chkCashKhr', 'chkCashUsd'].forEach(id => {
      document.getElementById(id).addEventListener('input', recalcCheckout);
    });
    document.getElementById('confirmCheckoutBtn').addEventListener('click', async () => {
      if (!state.checkoutOrder) return;
      try {
        await api(`/api/manager/orders/${state.checkoutOrder.id}/checkout`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            payment_method: state.checkoutMethod,
            discount_pct: Number(document.getElementById('chkDiscount').value) || 0,
            tax_rate: Number(document.getElementById('chkTax').value) || 0,
          }),
        });
        document.getElementById('checkoutModal').classList.add('hidden');
        showToast(`✅ គិតលុយ ${state.checkoutOrder.order_number} រួចរាល់!`);
        loadOrders();
      } catch (e) { showToast(e.message, 'error'); }
    });

    // Menu, Tables, Inventory, Reports, Users, Settings
    document.getElementById('menuSearchInput').addEventListener('input', renderMenuTable);
    document.getElementById('menuCatFilter').addEventListener('change', renderMenuTable);
    document.getElementById('addCategoryBtn').addEventListener('click', openCategoryModal);
    document.getElementById('addFoodBtn').addEventListener('click', () => openFoodModal(null));
    document.getElementById('addTableBtn').addEventListener('click', async () => {
      const inp = document.getElementById('newTableInput');
      if (!inp.value.trim()) return;
      try {
        await api('/api/manager/tables', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: inp.value.trim() }),
        });
        inp.value = '';
        showToast('បានបន្ថែមតុថ្មី!');
        loadTables();
      } catch (e) { showToast(e.message, 'error'); }
    });
    document.getElementById('addInvBtn').addEventListener('click', () => openInventoryModal(null));
    document.getElementById('repStart').addEventListener('change', loadReports);
    document.getElementById('repEnd').addEventListener('change', loadReports);
    document.getElementById('repTodayBtn').addEventListener('click', () => {
      const t = new Date().toISOString().slice(0, 10);
      document.getElementById('repStart').value = t;
      document.getElementById('repEnd').value = t;
      loadReports();
    });
    document.getElementById('repMonthBtn').addEventListener('click', () => {
      const t = new Date().toISOString().slice(0, 10);
      document.getElementById('repStart').value = t.slice(0, 8) + '01';
      document.getElementById('repEnd').value = t;
      loadReports();
    });
    document.getElementById('repCsvBtn').addEventListener('click', () => {
      const s = document.getElementById('repStart').value;
      const e = document.getElementById('repEnd').value;
      window.location.href = `/api/manager/reports/export.csv?start_date=${encodeURIComponent(s)}&end_date=${encodeURIComponent(e)}`;
    });
    document.getElementById('addUserBtn').addEventListener('click', openUserModal);
    document.getElementById('settingsForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/manager/settings', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            restaurant_name: document.getElementById('setStoreName').value.trim(),
            restaurant_phone: document.getElementById('setPhone').value.trim(),
            restaurant_address: document.getElementById('setAddress').value.trim(),
            tax_rate: document.getElementById('setVat').value,
            exchange_rate: document.getElementById('setRate').value,
          }),
        });
        showToast('រក្សាទុកការកំណត់ជោគជ័យ!');
        document.getElementById('storeTitle').textContent = document.getElementById('setStoreName').value.trim();
      } catch (err) { showToast(err.message, 'error'); }
    });
    document.getElementById('dbBackupBtn').addEventListener('click', () => {
      window.location.href = '/api/manager/db/backup';
    });
    document.getElementById('dbRestoreBtn').addEventListener('click', () => {
      const inp = document.getElementById('dbRestoreFile');
      const file = inp.files[0];
      if (!file) { showToast('សូមជ្រើសរើស File (.db) ជាមុនសិន!', 'warning'); return; }
      document.getElementById('formModalTitle').textContent = '⚠️ បញ្ជាក់ការស្តារទិន្នន័យ (Confirm Restore .db)';
      document.getElementById('formModalBody').innerHTML = `
        <div style="background:rgba(245,158,11,0.14); border:1px solid var(--warning); border-radius:10px; padding:12px; margin-bottom:14px; font-size:13px; line-height:1.6;">
          <b style="color:var(--warning);">ការព្រមាន (WARNING):</b><br/>
          ការស្តារទិន្នន័យពី File <code>${escapeHtml(file.name)}</code> នឹង <b>ជំនួសទិន្នន័យបច្ចុប្បន្នទាំងអស់</b> នៅក្នុងប្រព័ន្ធ!<br/>
          Restoring this database will overwrite all current live restaurant data.
        </div>
        <form id="restoreConfirmForm">
          <div class="form-group">
            <label class="form-label" for="restorePasswordInput">លេខកូដសម្ងាត់ Admin (Admin Password)</label>
            <input id="restorePasswordInput" class="input" type="password" placeholder="បញ្ចូលលេខសម្ងាត់ Admin..." autocomplete="current-password" required />
          </div>
          <div style="display:flex; gap:8px; justify-content:flex-end;">
            <button id="cancelRestoreBtn" class="btn" type="button">បោះបង់ (Cancel)</button>
            <button class="btn btn-primary" type="submit">📤 បញ្ជាក់ការស្តារ (Restore Now)</button>
          </div>
        </form>
      `;
      document.getElementById('formModal').classList.remove('hidden');
      setTimeout(() => document.getElementById('restorePasswordInput').focus(), 50);
      document.getElementById('cancelRestoreBtn').addEventListener('click', () => {
        document.getElementById('formModal').classList.add('hidden');
      });
      document.getElementById('restoreConfirmForm').addEventListener('submit', (e) => {
        e.preventDefault();
        const password = document.getElementById('restorePasswordInput').value;
        if (!password) return;
        const reader = new FileReader();
        reader.onload = async () => {
          try {
            await api('/api/manager/db/restore', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ data_base64: reader.result, password }),
            });
            inp.value = '';
            document.getElementById('formModal').classList.add('hidden');
            showToast('✅ ស្តារទិន្នន័យ (.db) រួចរាល់!');
            init().catch(() => {});
          } catch (err) { showToast(err.message, 'error'); }
        };
        reader.readAsDataURL(file);
      });
    });
    document.getElementById('dbResetBtn').addEventListener('click', () => {
      document.getElementById('formModalTitle').textContent = '⚠️ បញ្ជាក់ការលុបទិន្នន័យ (Confirm System Reset)';
      document.getElementById('formModalBody').innerHTML = `
        <div style="background:rgba(239,68,68,0.12); border:1px solid var(--danger); border-radius:10px; padding:12px; margin-bottom:14px; font-size:13px; line-height:1.6;">
          <b style="color:var(--danger);">ការព្រមានចុងក្រោយ (FINAL WARNING):</b><br/>
          ទិន្នន័យកុម្ម៉ង់ របាយការណ៍លក់ មុខម្ហូប តុ ស្តុក និងគណនីបន្ថែមទាំងអស់នឹងត្រូវលុបចោលជាអចិន្ត្រៃយ៍!<br/>
          All orders, sales history, custom menu items, tables, inventory, and added accounts will be permanently erased.
        </div>
        <form id="resetConfirmForm">
          <div class="form-group">
            <label class="form-label" for="resetConfirmInput">វាយពាក្យ <b>RESET</b> ដើម្បីបញ្ជាក់ (Type RESET to confirm)</label>
            <input id="resetConfirmInput" class="input" type="text" placeholder="RESET" autocomplete="off" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="resetPasswordInput">លេខកូដសម្ងាត់ Admin (Admin Password)</label>
            <input id="resetPasswordInput" class="input" type="password" placeholder="បញ្ចូលលេខសម្ងាត់ Admin..." autocomplete="current-password" required />
          </div>
          <div style="display:flex; gap:8px; justify-content:flex-end;">
            <button id="cancelResetBtn" class="btn" type="button">បោះបង់ (Cancel)</button>
            <button class="btn btn-outline-danger" type="submit" style="background:var(--danger); color:#fff; border-color:var(--danger);">
              🗑️ បញ្ជាក់ការលុប (Reset Now)
            </button>
          </div>
        </form>
      `;
      document.getElementById('formModal').classList.remove('hidden');
      document.getElementById('cancelResetBtn').addEventListener('click', () => {
        document.getElementById('formModal').classList.add('hidden');
      });
      document.getElementById('resetConfirmForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const val = document.getElementById('resetConfirmInput').value.trim();
        const password = document.getElementById('resetPasswordInput').value;
        if (val !== 'RESET') {
          showToast('សូមវាយពាក្យ RESET ឱ្យបានត្រឹមត្រូវ!', 'warning');
          return;
        }
        try {
          await api('/api/manager/db/reset', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ confirm: 'RESET', password }),
          });
          document.getElementById('formModal').classList.add('hidden');
          showToast('✅ បានកំណត់ប្រព័ន្ធឡើងវិញទៅទិន្នន័យថ្មីរួចរាល់!');
          init().catch(() => {});
        } catch (err) { showToast(err.message, 'error'); }
      });
    });
    document.getElementById('closeFormModal').addEventListener('click', () => {
      document.getElementById('formModal').classList.add('hidden');
    });
  }

  initTheme();
  bindEvents();
  init().catch(() => {});
  setInterval(() => {
    if (state.activeTab === 'orders') loadOrders();
  }, 3000);
})();
