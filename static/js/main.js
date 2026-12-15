// CampusBite Global UX: Dark Mode, CSRF Fetch, Toasts, Mini Cart Drawer, Table Tools
(function () {
  "use strict";

  // 1. Dark Mode Toggle
  const htmlEl = document.documentElement;
  const toggleBtn = document.getElementById("themeToggle");
  const savedTheme = localStorage.getItem("canteenTheme") || "light";
  htmlEl.setAttribute("data-bs-theme", savedTheme);

  function updateThemeIcon(theme) {
    if (!toggleBtn) return;
    toggleBtn.innerHTML =
      theme === "dark"
        ? '<i class="bi bi-sun-fill"></i> Light'
        : '<i class="bi bi-moon-fill"></i> Dark';
  }
  updateThemeIcon(savedTheme);

  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      const nextTheme = htmlEl.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      htmlEl.setAttribute("data-bs-theme", nextTheme);
      localStorage.setItem("canteenTheme", nextTheme);
      updateThemeIcon(nextTheme);
    });
  }

  // 2. CSRF-aware Fetch Helper
  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  window.apiFetch = async function (url, options = {}) {
    const headers = Object.assign(
      { "X-CSRFToken": getCsrfToken(), "X-Requested-With": "XMLHttpRequest" },
      options.headers || {}
    );
    const resp = await fetch(url, Object.assign({}, options, { headers }));
    const contentType = resp.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await resp.json() : await resp.text();
    if (!resp.ok) {
      const msg = (data && data.error) || `Request failed (${resp.status})`;
      throw new Error(msg);
    }
    return data;
  };

  // 3. Bootstrap Toast Notification Helper
  window.showToast = function (message, category = "info", undoCallback = null) {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const bgMap = {
      success: "text-bg-success",
      danger: "text-bg-danger",
      warning: "text-bg-warning",
      info: "text-bg-primary",
    };
    const cls = bgMap[category] || "text-bg-dark";

    const toastEl = document.createElement("div");
    toastEl.className = `toast align-items-center ${cls} border-0 shadow`;
    toastEl.setAttribute("role", "alert");
    toastEl.setAttribute("aria-live", "assertive");
    toastEl.setAttribute("aria-atomic", "true");

    const undoHtml = undoCallback
      ? `<button type="button" class="btn btn-sm btn-light ms-2 py-0 px-2 toast-undo-btn">Undo</button>`
      : "";

    toastEl.innerHTML = `
      <div class="d-flex align-items-center">
        <div class="toast-body d-flex align-items-center flex-grow-1">
          <span>${escapeHtml(message)}</span>
          ${undoHtml}
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
    `;

    container.appendChild(toastEl);
    const bsToast = new bootstrap.Toast(toastEl, { delay: 4000 });
    if (undoCallback) {
      toastEl.querySelector(".toast-undo-btn").addEventListener("click", function () {
        undoCallback();
        bsToast.hide();
      });
    }
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
    bsToast.show();
  };

  window.escapeHtml = function (str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
  };

  // Convert Flask flash messages into Toasts on page load
  document.querySelectorAll("#flashData span").forEach((el) => {
    const cat = el.getAttribute("data-category") || "info";
    const msg = el.getAttribute("data-message") || "";
    if (msg) window.showToast(msg, cat);
  });

  // 4. Button Loading Spinner Helper
  window.setBtnLoading = function (btn, isLoading) {
    if (!btn) return;
    if (isLoading) {
      btn.dataset.origHtml = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span>Loading...`;
    } else if (btn.dataset.origHtml) {
      btn.innerHTML = btn.dataset.origHtml;
      btn.disabled = false;
    }
  };

  // 5. Navbar Cart Badge & Mini Cart Drawer
  window.updateNavCartBadge = function (count) {
    const badge = document.getElementById("navCartBadge");
    if (!badge) return;
    badge.textContent = count;
    badge.classList.toggle("d-none", count <= 0);
    badge.classList.remove("badge-bounce");
    void badge.offsetWidth;
    badge.classList.add("badge-bounce");
  };

  window.refreshMiniCart = async function () {
    const body = document.getElementById("miniCartBody");
    const footer = document.getElementById("miniCartFooter");
    if (!body) return;
    try {
      const data = await window.apiFetch("/api/cart");
      window.updateNavCartBadge(data.count);
      if (!data.items.length) {
        body.innerHTML = `
          <div class="text-center py-5 text-muted">
            <i class="bi bi-cart-x fs-1 d-block mb-2"></i>
            <p class="mb-3">Your cart is empty &mdash; browse the menu!</p>
            <a href="/menu" class="btn btn-warning btn-sm">Browse Menu</a>
          </div>`;
        if (footer) footer.classList.add("d-none");
        return;
      }

      body.innerHTML = data.items
        .map(
          (entry) => `
          <div class="d-flex justify-content-between align-items-center border-bottom py-2">
            <div class="d-flex align-items-center gap-2 me-2">
              <img src="${escapeHtml(entry.image_url)}" alt="${escapeHtml(entry.name)}" class="thumb-img"
                   onerror="this.classList.add('d-none'); this.nextElementSibling.classList.remove('d-none');">
              <span class="thumb-fallback d-none">${escapeHtml(entry.emoji || '🍽️')}</span>
              <div>
                <div class="fw-semibold small">${escapeHtml(entry.name)}</div>
                <div class="text-muted small">Rs. ${entry.price.toFixed(2)}</div>
              </div>
            </div>
            <div class="d-flex align-items-center gap-1">
              <button class="btn btn-outline-secondary btn-sm py-0 px-2" onclick="window.updateCartQtyAjax(${entry.id}, ${entry.qty - 1})">-</button>
              <span class="px-1 small fw-semibold">${entry.qty}</span>
              <button class="btn btn-outline-secondary btn-sm py-0 px-2" onclick="window.updateCartQtyAjax(${entry.id}, ${entry.qty + 1})">+</button>
              <button class="btn btn-outline-danger btn-sm py-0 px-1 ms-1" onclick="window.removeCartItemAjax(${entry.id})" aria-label="Remove"><i class="bi bi-trash"></i></button>
            </div>
          </div>`
        )
        .join("");

      document.getElementById("mcSubtotal").textContent = `Rs. ${data.subtotal.toFixed(2)}`;
      document.getElementById("mcTax").textContent = `Rs. ${data.tax.toFixed(2)}`;
      document.getElementById("mcTotal").textContent = `Rs. ${data.total.toFixed(2)}`;
      if (footer) footer.classList.remove("d-none");
    } catch (err) {
      body.innerHTML = `<div class="alert alert-danger m-2">${escapeHtml(err.message)}</div>`;
    }
  };

  window.addToCartAjax = async function (itemId, qty = 1, btn = null) {
    if (btn) window.setBtnLoading(btn, true);
    try {
      const data = await window.apiFetch(`/api/cart/add/${itemId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quantity: qty }),
      });
      window.updateNavCartBadge(data.count);
      window.showToast(`${data.item_name} added`, "success", function () {
        window.updateCartQtyAjax(itemId, data.new_qty - qty);
      });
      const drawer = document.getElementById("miniCartDrawer");
      if (drawer && drawer.classList.contains("show")) {
        window.refreshMiniCart();
      }
    } catch (err) {
      window.showToast(err.message, "danger");
    } finally {
      if (btn) window.setBtnLoading(btn, false);
    }
  };

  window.updateCartQtyAjax = async function (itemId, qty) {
    try {
      const data = await window.apiFetch(`/api/cart/update/${itemId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ quantity: qty }),
      });
      window.updateNavCartBadge(data.count);
      window.refreshMiniCart();
      if (typeof window.onCartMutated === "function") window.onCartMutated(data);
    } catch (err) {
      window.showToast(err.message, "danger");
    }
  };

  window.removeCartItemAjax = async function (itemId) {
    try {
      const data = await window.apiFetch(`/api/cart/remove/${itemId}`, { method: "POST" });
      window.updateNavCartBadge(data.count);
      window.refreshMiniCart();
      if (typeof window.onCartMutated === "function") window.onCartMutated(data);
    } catch (err) {
      window.showToast(err.message, "danger");
    }
  };

  const miniCartDrawer = document.getElementById("miniCartDrawer");
  if (miniCartDrawer) {
    miniCartDrawer.addEventListener("show.bs.offcanvas", window.refreshMiniCart);
  }

  // 6. Keyboard Support (Esc closes modals/offcanvas, Enter confirms active confirm modal)
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal.show").forEach((m) => {
        const inst = bootstrap.Modal.getInstance(m);
        if (inst) inst.hide();
      });
    } else if (e.key === "Enter") {
      const activeModal = document.querySelector(".modal.show[data-enter-confirm='true']");
      if (activeModal && document.activeElement.tagName !== "TEXTAREA") {
        const confirmBtn = activeModal.querySelector("[data-confirm-btn]");
        if (confirmBtn) {
          e.preventDefault();
          confirmBtn.click();
        }
      }
    }
  });

  // 7. Searchable, Sortable, Paginated Table Helper
  window.initInteractiveTable = function (tableId, searchId, paginationId, pageSize = 8) {
    const table = document.getElementById(tableId);
    const searchInput = document.getElementById(searchId);
    const pagNav = document.getElementById(paginationId);
    if (!table) return;

    const tbody = table.querySelector("tbody");
    const allRows = Array.from(tbody.querySelectorAll("tr"));
    let filteredRows = [...allRows];
    let currentPage = 1;
    let sortCol = -1;
    let sortAsc = true;

    function render() {
      const totalPages = Math.max(1, Math.ceil(filteredRows.length / pageSize));
      currentPage = Math.min(currentPage, totalPages);
      const start = (currentPage - 1) * pageSize;
      const pageRows = filteredRows.slice(start, start + pageSize);

      tbody.innerHTML = "";
      pageRows.forEach((r) => tbody.appendChild(r));

      if (pagNav) {
        pagNav.innerHTML = "";
        for (let p = 1; p <= totalPages; p++) {
          const li = document.createElement("li");
          li.className = `page-item ${p === currentPage ? "active" : ""}`;
          li.innerHTML = `<button type="button" class="page-link">${p}</button>`;
          li.querySelector("button").addEventListener("click", () => {
            currentPage = p;
            render();
          });
          pagNav.appendChild(li);
        }
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        const q = this.value.toLowerCase().trim();
        filteredRows = allRows.filter((r) => r.textContent.toLowerCase().includes(q));
        currentPage = 1;
        render();
      });
    }

    table.querySelectorAll("thead th[data-sort]").forEach((th, idx) => {
      th.style.cursor = "pointer";
      th.addEventListener("click", function () {
        sortAsc = sortCol === idx ? !sortAsc : true;
        sortCol = idx;
        filteredRows.sort((a, b) => {
          const tA = (a.children[idx]?.textContent || "").trim().toLowerCase();
          const tB = (b.children[idx]?.textContent || "").trim().toLowerCase();
          return sortAsc ? tA.localeCompare(tB, undefined, { numeric: true }) : tB.localeCompare(tA, undefined, { numeric: true });
        });
        render();
      });
    });

    render();
  };
})();
