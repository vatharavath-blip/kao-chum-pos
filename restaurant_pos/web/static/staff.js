(function () {
  const state = {
    user: null,
    store: { restaurant_name: 'ផ្ទះគោជុំ (Kao Chum BBQ)', tax_rate: 0, exchange_rate: 4100 },
    tables: [],
    categories: [],
    foods: [],
    selectedTableName: null,
    selectedCategoryId: null,
    cartsByTable: {}, // { tableName: { foodId: { food, quantity } } }
    notesByTable: {}, // { tableName: string }
    currentPendingOrder: null,
  };

  function getActiveCart() {
    const key = state.selectedTableName || '__default__';
    if (!state.cartsByTable[key]) state.cartsByTable[key] = {};
    return state.cartsByTable[key];
  }

  function clearActiveCart() {
    const key = state.selectedTableName || '__default__';
    state.cartsByTable[key] = {};
    state.notesByTable[key] = '';
    const noteEl = document.getElementById('orderNote');
    if (noteEl) noteEl.value = '';
  }

  function syncNoteInputForTable() {
    const key = state.selectedTableName || '__default__';
    const noteEl = document.getElementById('orderNote');
    if (noteEl) noteEl.value = state.notesByTable[key] || '';
  }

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
    const container = document.getElementById('toastContainer');
    const el = document.createElement('div');
    el.className = `toast ${type === 'error' ? 'error' : type === 'warning' ? 'warning' : ''}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3200);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    if (res.status === 401) {
      window.location.href = '/?next=/staff';
      throw new Error('Unauthorized');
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

  async function loadInitialData() {
    const [meRes, storeRes, tablesRes, catsRes, foodsRes] = await Promise.all([
      api('/api/me'),
      fetch('/api/store-info').then(r => r.json()),
      api('/api/tables'),
      api('/api/categories'),
      api('/api/foods?available_only=1'),
    ]);

    state.user = meRes.user;
    state.store = storeRes;
    state.tables = tablesRes.tables || [];
    state.categories = catsRes.categories || [];
    state.foods = foodsRes.foods || [];

    document.getElementById('storeTitle').textContent = state.store.restaurant_name;
    document.getElementById('staffBadge').textContent = `បុគ្គលិក: ${state.user.full_name}`;
    document.getElementById('taxTitleLbl').textContent = `អាករ ${state.store.tax_rate}% (VAT):`;

    if (['admin', 'manager'].includes(state.user.role)) {
      document.getElementById('managerSwitchBtn').classList.remove('hidden');
    }

    if (!state.selectedTableName && state.tables.length > 0) {
      state.selectedTableName = state.tables[0].name;
    }

    renderTables();
    renderCategories();
    renderFoods();
    await loadTablePendingOrder();
    renderCart();
  }

  async function refreshLiveStatus() {
    try {
      const [tablesRes, foodsRes] = await Promise.all([
        api('/api/tables'),
        api('/api/foods?available_only=1'),
      ]);
      state.tables = tablesRes.tables || [];
      state.foods = foodsRes.foods || [];
      renderTables();
      renderFoods();
      await loadTablePendingOrder();
    } catch (e) {
      // ignore transient poll error
    }
  }

  async function loadTablePendingOrder() {
    if (!state.selectedTableName) {
      state.currentPendingOrder = null;
      updatePendingBanner();
      return;
    }
    try {
      const data = await api(`/api/tables/${encodeURIComponent(state.selectedTableName)}/pending`);
      state.currentPendingOrder = data.order || null;
    } catch (e) {
      state.currentPendingOrder = null;
    }
    updatePendingBanner();
  }

  function updatePendingBanner() {
    const notice = document.getElementById('openTableNotice');
    const viewBtn = document.getElementById('viewTableOrderBtn');
    if (state.currentPendingOrder) {
      notice.classList.remove('hidden');
      viewBtn.classList.remove('hidden');
      document.getElementById('openOrderNum').textContent = state.currentPendingOrder.order_number;
      document.getElementById('openOrderTotal').textContent = formatKhr(state.currentPendingOrder.grand_total);
    } else {
      notice.classList.add('hidden');
      viewBtn.classList.add('hidden');
    }
  }

  function renderTables() {
    const strip = document.getElementById('tablesStrip');
    strip.innerHTML = '';
    state.tables.forEach((t) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `table-chip ${t.name === state.selectedTableName ? 'active' : ''}`;
      const hasOpen = t.pending_count > 0;
      const draftCount = Object.values(state.cartsByTable[t.name] || {}).reduce((s, it) => s + it.quantity, 0);
      const draftBadge = draftCount > 0 ? ` <small style="opacity:0.85;">(${draftCount})</small>` : '';
      btn.innerHTML = `${hasOpen ? '<span class="dot-open"></span>' : ''}<span>តុ ${escapeHtml(t.name)}${draftBadge}</span>`;
      btn.addEventListener('click', async () => {
        state.selectedTableName = t.name;
        syncNoteInputForTable();
        renderTables();
        renderFoods();
        renderCart();
        await loadTablePendingOrder();
      });
      strip.appendChild(btn);
    });
    const label = state.selectedTableName ? `តុ ${state.selectedTableName}` : '--';
    document.getElementById('selectedTableLabel').textContent = label;
    document.getElementById('mobileTableName').textContent = state.selectedTableName || '--';
  }

  function renderCategories() {
    const strip = document.getElementById('catsStrip');
    strip.innerHTML = '';

    const allBtn = document.createElement('button');
    allBtn.type = 'button';
    allBtn.className = `cat-pill ${state.selectedCategoryId === null ? 'active' : ''}`;
    allBtn.textContent = 'ទាំងអស់ (All)';
    allBtn.addEventListener('click', () => {
      state.selectedCategoryId = null;
      renderCategories();
      renderFoods();
    });
    strip.appendChild(allBtn);

    state.categories.forEach((c) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `cat-pill ${state.selectedCategoryId === c.id ? 'active' : ''}`;
      btn.textContent = c.name;
      btn.addEventListener('click', () => {
        state.selectedCategoryId = c.id;
        renderCategories();
        renderFoods();
      });
      strip.appendChild(btn);
    });
  }

  function getFilteredFoods() {
    const q = document.getElementById('searchInput').value.trim().toLowerCase();
    return state.foods.filter((f) => {
      if (state.selectedCategoryId !== null && f.category_id !== state.selectedCategoryId) return false;
      if (q && !f.name.toLowerCase().includes(q)) return false;
      return true;
    });
  }

  function renderFoods() {
    const grid = document.getElementById('foodsGrid');
    const list = getFilteredFoods();
    grid.innerHTML = '';

    if (list.length === 0) {
      grid.innerHTML = '<div style="grid-column:1/-1; text-align:center; color:var(--text-muted); padding:40px;">រកមិនឃើញមុខម្ហូបទេ (No foods found)</div>';
      return;
    }

    list.forEach((f) => {
      const outOfStock = f.stock_quantity === 0;
      const inCartQty = getActiveCart()[f.id]?.quantity || 0;
      const initials = f.name.split(/\s+/).filter(Boolean).map(w => w[0]).join('').slice(0, 2).toUpperCase() || 'BBQ';

      const card = document.createElement('div');
      card.className = `food-card ${outOfStock ? 'disabled' : ''}`;

      const stockLabel = outOfStock
        ? '<span style="color:var(--danger); font-weight:700;">អស់ស្តុក</span>'
        : f.stock_quantity === -1
          ? 'មានក្នុងស្តុក'
          : `ស្តុក: ${f.stock_quantity}`;

      card.innerHTML = `
        <div class="food-img-box">
          ${f.image_url ? `<img src="${escapeHtml(f.image_url)}" alt="${escapeHtml(f.name)}" loading="lazy" />` : `<span>${escapeHtml(initials)}</span>`}
          ${inCartQty > 0 ? `<span class="food-qty-badge">${inCartQty}</span>` : ''}
        </div>
        <div class="food-body">
          <div class="food-cat">${escapeHtml(f.category_name)}</div>
          <div class="food-name">${escapeHtml(f.name)}</div>
          <div class="food-stock">${stockLabel}</div>
          <div class="food-footer">
            <div>
              <div class="food-price">${formatKhr(f.price)}</div>
              <div class="food-price-usd">${formatUsd(f.price)}</div>
            </div>
            <button class="add-circle" type="button" ${outOfStock ? 'disabled' : ''}>+</button>
          </div>
        </div>
      `;

      if (!outOfStock) {
        card.addEventListener('click', () => addToCart(f));
      }
      grid.appendChild(card);
    });
  }

  function addToCart(food) {
    const cart = getActiveCart();
    const existing = cart[food.id];
    const currentQty = existing ? existing.quantity : 0;
    if (food.stock_quantity !== -1 && currentQty + 1 > food.stock_quantity) {
      showToast(`ស្តុក '${food.name}' មានមិនគ្រប់គ្រាន់ទេ!`, 'error');
      return;
    }
    cart[food.id] = { food, quantity: currentQty + 1 };
    renderTables();
    renderCart();
    renderFoods();
  }

  function updateQty(foodId, delta) {
    const cart = getActiveCart();
    const entry = cart[foodId];
    if (!entry) return;
    const nextQty = entry.quantity + delta;
    if (nextQty <= 0) {
      delete cart[foodId];
    } else {
      if (entry.food.stock_quantity !== -1 && nextQty > entry.food.stock_quantity) {
        showToast(`ស្តុក '${entry.food.name}' មានមិនគ្រប់គ្រាន់ទេ!`, 'error');
        return;
      }
      entry.quantity = nextQty;
    }
    renderTables();
    renderCart();
    renderFoods();
  }

  function renderCart() {
    const box = document.getElementById('cartItems');
    const items = Object.values(getActiveCart());
    let subtotal = 0;
    let totalCount = 0;

    if (items.length === 0) {
      box.innerHTML = '<div style="text-align:center; color:var(--text-muted); margin-top:40px;">សូមជ្រើសរើសមុខម្ហូបពីបញ្ជីខាងឆ្វេង</div>';
    } else {
      box.innerHTML = '';
      items.forEach(({ food, quantity }) => {
        const lineTotal = food.price * quantity;
        subtotal += lineTotal;
        totalCount += quantity;

        const row = document.createElement('div');
        row.className = 'cart-item';
        row.innerHTML = `
          <div class="cart-item-info">
            <div class="cart-item-name">${escapeHtml(food.name)}</div>
            <div class="cart-item-sub">${formatKhr(food.price)} × ${quantity} = <b>${formatKhr(lineTotal)}</b></div>
          </div>
          <div class="stepper">
            <button type="button" data-act="dec">−</button>
            <span>${quantity}</span>
            <button type="button" data-act="inc">+</button>
          </div>
        `;
        row.querySelector('[data-act="dec"]').addEventListener('click', () => updateQty(food.id, -1));
        row.querySelector('[data-act="inc"]').addEventListener('click', () => updateQty(food.id, 1));
        box.appendChild(row);
      });
    }

    const taxRate = Number(state.store.tax_rate) || 0;
    const taxVal = subtotal * (taxRate / 100);
    const grand = subtotal + taxVal;

    document.getElementById('subtotalLbl').textContent = formatKhr(subtotal);
    document.getElementById('taxLbl').textContent = formatKhr(taxVal);
    document.getElementById('grandTotalLbl').textContent = formatKhr(grand);
    document.getElementById('usdTotalLbl').textContent = formatUsd(grand);
    document.getElementById('mobileItemCount').textContent = totalCount;
    document.getElementById('mobileTotalVal').textContent = formatKhr(grand);
  }

  async function submitOrder() {
    const items = Object.values(getActiveCart());
    if (items.length === 0) {
      showToast('សូមជ្រើសរើសមុខម្ហូបជាមុនសិន!', 'warning');
      return;
    }
    if (!state.selectedTableName) {
      showToast('សូមជ្រើសរើសលេខតុ!', 'warning');
      return;
    }

    const btn = document.getElementById('submitOrderBtn');
    btn.disabled = true;
    btn.textContent = 'កំពុងបញ្ជូន...';

    try {
      const payload = {
        table_number: state.selectedTableName,
        items: items.map(({ food, quantity }) => ({ food_id: food.id, quantity })),
        note: document.getElementById('orderNote').value.trim(),
        append_to_existing: document.getElementById('appendOrderCheckbox').checked,
      };
      const res = await api('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      clearActiveCart();
      document.getElementById('cartPane').classList.remove('mobile-open');
      showToast(`បានបញ្ជូនកុម្ម៉ង់ ${res.order.order_number} ទៅ Manager & ផ្ទះបាយជោគជ័យ!`);
      renderCart();
      await refreshLiveStatus();
    } catch (e) {
      showToast(e.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = '✅ បញ្ជូនកុម្ម៉ង់';
    }
  }

  function showExistingOrderModal() {
    const order = state.currentPendingOrder;
    if (!order) return;
    document.getElementById('modalTableTitle').textContent = order.table_number;
    const body = document.getElementById('modalOrderBody');
    const itemsHtml = (order.items || []).map(it => `
      <div class="order-item-line">
        <span><b>${it.quantity}×</b> ${escapeHtml(it.food_name)}</span>
        <span>${formatKhr(it.total_price)}</span>
      </div>
    `).join('');
    body.innerHTML = `
      <div style="font-size:13px; color:var(--text-muted);">
        លេខកុម្ម៉ង់: <b>${escapeHtml(order.order_number)}</b> • ផ្ទះបាយ: <b>${escapeHtml(order.kitchen_status)}</b>
      </div>
      ${order.note ? `<div style="font-size:12px; color:var(--warning);">ចំណាំ: ${escapeHtml(order.note)}</div>` : ''}
      <div class="order-items-box">${itemsHtml}</div>
      <div class="sum-row sum-grand">
        <span>សរុបបច្ចុប្បន្ន:</span>
        <span class="val">${formatKhr(order.grand_total)}</span>
      </div>
    `;
    document.getElementById('tableOrderModal').classList.remove('hidden');
  }

  function bindEvents() {
    document.getElementById('searchInput').addEventListener('input', renderFoods);
    document.getElementById('refreshBtn').addEventListener('click', refreshLiveStatus);
    document.getElementById('orderNote').addEventListener('input', (e) => {
      const key = state.selectedTableName || '__default__';
      state.notesByTable[key] = e.target.value;
    });
    document.getElementById('clearCartBtn').addEventListener('click', () => {
      clearActiveCart();
      renderTables();
      renderCart();
      renderFoods();
    });
    document.getElementById('submitOrderBtn').addEventListener('click', submitOrder);

    document.getElementById('openMobileCartBtn').addEventListener('click', () => {
      document.getElementById('cartPane').classList.add('mobile-open');
      document.getElementById('closeMobileCartBtn').classList.remove('hidden');
    });
    document.getElementById('closeMobileCartBtn').addEventListener('click', () => {
      document.getElementById('cartPane').classList.remove('mobile-open');
    });

    document.getElementById('viewTableOrderBtn').addEventListener('click', showExistingOrderModal);
    document.getElementById('closeTableOrderModal').addEventListener('click', () => {
      document.getElementById('tableOrderModal').classList.add('hidden');
    });

    const addTableModal = document.getElementById('addTableModal');
    const newTableInput = document.getElementById('newTableNumberInput');
    const closeAddTable = () => addTableModal.classList.add('hidden');
    document.getElementById('addTableBtn').addEventListener('click', () => {
      newTableInput.value = '';
      addTableModal.classList.remove('hidden');
      setTimeout(() => newTableInput.focus(), 50);
    });
    document.getElementById('closeAddTableModal').addEventListener('click', closeAddTable);
    document.getElementById('cancelAddTableBtn').addEventListener('click', closeAddTable);
    addTableModal.addEventListener('click', (e) => {
      if (e.target === addTableModal) closeAddTable();
    });
    document.getElementById('addTableForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const raw = newTableInput.value.trim();
      if (!raw) return;
      try {
        const res = await api('/api/tables', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: raw })
        });
        const tablesRes = await api('/api/tables');
        state.tables = tablesRes.tables || [];
        state.selectedTableName = res.name;
        syncNoteInputForTable();
        renderTables();
        renderFoods();
        renderCart();
        await loadTablePendingOrder();
        closeAddTable();
        showToast(res.existed ? `បានជ្រើសរើសតុ ${res.name}` : `បានបន្ថែមតុ ${res.name}`);
      } catch (err) {
        showToast(err.message || 'Failed to add table', 'error');
      }
    });

    document.getElementById('logoutBtn').addEventListener('click', async () => {
      await fetch('/api/logout', { method: 'POST' });
      window.location.href = '/';
    });
  }

  initTheme();
  bindEvents();
  loadInitialData().catch(() => {});
  setInterval(refreshLiveStatus, 6000);
})();
