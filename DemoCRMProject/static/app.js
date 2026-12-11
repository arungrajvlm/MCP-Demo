const API_BASE = "/api/v1/contractors";

const state = {
  page: 1,
  pageSize: 20,
  totalPages: 1,
  q: "",
  status: "",
  specialty: "",
  taxClassification: "",
  sortBy: "id",
  sortOrder: "asc",
  items: [],
};

const els = {
  statTotal: document.getElementById("statTotal"),
  statActiveAvailable: document.getElementById("statActiveAvailable"),
  statAvgRate: document.getElementById("statAvgRate"),
  statCapacity: document.getElementById("statCapacity"),
  searchInput: document.getElementById("searchInput"),
  statusFilter: document.getElementById("statusFilter"),
  specialtyFilter: document.getElementById("specialtyFilter"),
  taxFilter: document.getElementById("taxFilter"),
  sortSelect: document.getElementById("sortSelect"),
  pageSizeSelect: document.getElementById("pageSizeSelect"),
  resetFiltersBtn: document.getElementById("resetFiltersBtn"),
  resultsSummary: document.getElementById("resultsSummary"),
  tableBody: document.getElementById("contractorsTableBody"),
  prevPageBtn: document.getElementById("prevPageBtn"),
  nextPageBtn: document.getElementById("nextPageBtn"),
  pageIndicator: document.getElementById("pageIndicator"),
  addContractorBtn: document.getElementById("addContractorBtn"),
  modal: document.getElementById("contractorModal"),
  modalTitle: document.getElementById("modalTitle"),
  form: document.getElementById("contractorForm"),
  formError: document.getElementById("formError"),
  toast: document.getElementById("toast"),
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showToast(message) {
  els.toast.textContent = message;
  els.toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    els.toast.classList.add("hidden");
  }, 3000);
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}

async function loadStats() {
  try {
    const stats = await fetchJson(`${API_BASE}/stats`);
    els.statTotal.textContent = stats.total_contractors.toLocaleString();
    const active = stats.by_status.active || 0;
    const available = stats.by_status.available || 0;
    els.statActiveAvailable.textContent = `${active.toLocaleString()} / ${available.toLocaleString()}`;
    els.statAvgRate.textContent = `$${stats.average_hourly_rate.toFixed(2)}/hr`;
    els.statCapacity.textContent = `${stats.total_weekly_capacity_hours.toLocaleString()} hrs`;

    const currentSpecialty = els.specialtyFilter.value;
    const specialties = Object.keys(stats.by_specialty || {});
    els.specialtyFilter.innerHTML = `<option value="">All Specialties</option>`;
    specialties.forEach((spec) => {
      const opt = document.createElement("option");
      opt.value = spec;
      opt.textContent = `${spec} (${stats.by_specialty[spec]})`;
      els.specialtyFilter.appendChild(opt);
    });
    els.specialtyFilter.value = currentSpecialty;
  } catch (err) {
    console.error("Failed to load stats:", err);
  }
}

async function loadContractors() {
  const params = new URLSearchParams({
    page: String(state.page),
    page_size: String(state.pageSize),
    sort_by: state.sortBy,
    sort_order: state.sortOrder,
  });
  if (state.q) params.set("q", state.q);
  if (state.status) params.set("status", state.status);
  if (state.specialty) params.set("specialty", state.specialty);
  if (state.taxClassification) params.set("tax_classification", state.taxClassification);

  try {
    const data = await fetchJson(`${API_BASE}?${params.toString()}`);
    state.items = data.items;
    state.totalPages = data.total_pages;
    renderTable(data);
  } catch (err) {
    els.tableBody.innerHTML = `<tr><td colspan="9" class="empty-state">Error: ${escapeHtml(err.message)}</td></tr>`;
  }
}

function renderTable(data) {
  const start = data.total === 0 ? 0 : (data.page - 1) * data.page_size + 1;
  const end = Math.min(data.page * data.page_size, data.total);
  els.resultsSummary.textContent = `Showing ${start}-${end} of ${data.total.toLocaleString()} contractors`;
  els.pageIndicator.textContent = `Page ${data.page} of ${data.total_pages}`;
  els.prevPageBtn.disabled = data.page <= 1;
  els.nextPageBtn.disabled = data.page >= data.total_pages;

  if (!data.items.length) {
    els.tableBody.innerHTML = `<tr><td colspan="9" class="empty-state">No contractors match your filters.</td></tr>`;
    return;
  }

  els.tableBody.innerHTML = data.items
    .map((c) => {
      const skillsHtml = (c.skills || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .slice(0, 4)
        .map((s) => `<span class="skill-tag">${escapeHtml(s)}</span>`)
        .join("");

      return `
        <tr>
          <td><span class="code-pill">${escapeHtml(c.contractor_code)}</span></td>
          <td>
            <div class="person-name">${escapeHtml(c.first_name)} ${escapeHtml(c.last_name)}</div>
            <div class="person-sub">${escapeHtml(c.email)}</div>
            ${c.company_name ? `<div class="person-sub">${escapeHtml(c.company_name)}</div>` : ""}
          </td>
          <td>
            <div>${escapeHtml(c.specialty)}</div>
            <div class="skills-list">${skillsHtml}</div>
          </td>
          <td>$${Number(c.hourly_rate).toFixed(2)}/hr<div class="person-sub">${c.availability_hours_per_week}h/wk</div></td>
          <td><span class="badge badge-${escapeHtml(c.status)}">${escapeHtml(c.status.replace("_", " "))}</span></td>
          <td>${escapeHtml(c.tax_classification)}</td>
          <td>
            <div>${escapeHtml(c.location)}</div>
            <div class="person-sub">${escapeHtml(c.country)}</div>
          </td>
          <td>&#9733; ${Number(c.rating).toFixed(1)}</td>
          <td class="actions-col">
            <div class="row-actions">
              <button class="btn btn-secondary btn-sm" type="button" data-action="edit" data-id="${c.id}">Edit</button>
              <button class="btn btn-danger btn-sm" type="button" data-action="delete" data-id="${c.id}">Delete</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");
}

function openModal(contractor = null) {
  els.form.reset();
  els.formError.classList.add("hidden");
  document.getElementById("contractorId").value = contractor ? contractor.id : "";
  els.modalTitle.textContent = contractor
    ? `Edit ${contractor.contractor_code} (${contractor.first_name} ${contractor.last_name})`
    : "Add Contractor";

  if (contractor) {
    document.getElementById("firstName").value = contractor.first_name;
    document.getElementById("lastName").value = contractor.last_name;
    document.getElementById("email").value = contractor.email;
    document.getElementById("phone").value = contractor.phone;
    document.getElementById("companyName").value = contractor.company_name || "";
    document.getElementById("specialty").value = contractor.specialty;
    document.getElementById("skills").value = contractor.skills;
    document.getElementById("hourlyRate").value = contractor.hourly_rate;
    document.getElementById("availabilityHours").value = contractor.availability_hours_per_week;
    document.getElementById("status").value = contractor.status;
    document.getElementById("taxClassification").value = contractor.tax_classification;
    document.getElementById("location").value = contractor.location;
    document.getElementById("country").value = contractor.country;
    document.getElementById("rating").value = contractor.rating;
    document.getElementById("notes").value = contractor.notes || "";
  }

  els.modal.classList.remove("hidden");
}

function closeModal() {
  els.modal.classList.add("hidden");
}

async function handleSave(event) {
  event.preventDefault();
  els.formError.classList.add("hidden");

  const id = document.getElementById("contractorId").value;
  const payload = {
    first_name: document.getElementById("firstName").value.trim(),
    last_name: document.getElementById("lastName").value.trim(),
    email: document.getElementById("email").value.trim(),
    phone: document.getElementById("phone").value.trim(),
    company_name: document.getElementById("companyName").value.trim() || null,
    specialty: document.getElementById("specialty").value.trim(),
    skills: document.getElementById("skills").value.trim(),
    hourly_rate: Number(document.getElementById("hourlyRate").value),
    availability_hours_per_week: Number(document.getElementById("availabilityHours").value),
    status: document.getElementById("status").value,
    tax_classification: document.getElementById("taxClassification").value,
    location: document.getElementById("location").value.trim(),
    country: document.getElementById("country").value.trim(),
    rating: Number(document.getElementById("rating").value),
    notes: document.getElementById("notes").value.trim() || null,
  };

  try {
    if (id) {
      await fetchJson(`${API_BASE}/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
      showToast("Contractor updated.");
    } else {
      await fetchJson(API_BASE, { method: "POST", body: JSON.stringify(payload) });
      showToast("Contractor created.");
    }
    closeModal();
    await Promise.all([loadStats(), loadContractors()]);
  } catch (err) {
    els.formError.textContent = err.message;
    els.formError.classList.remove("hidden");
  }
}

async function handleDelete(id) {
  const contractor = state.items.find((item) => item.id === id);
  const label = contractor ? `${contractor.first_name} ${contractor.last_name} (${contractor.contractor_code})` : `#${id}`;
  if (!confirm(`Delete contractor ${label}?`)) return;

  try {
    await fetchJson(`${API_BASE}/${id}`, { method: "DELETE" });
    showToast("Contractor deleted.");
    await Promise.all([loadStats(), loadContractors()]);
  } catch (err) {
    showToast(`Error: ${err.message}`);
  }
}

function wireEvents() {
  let searchTimer;
  els.searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.q = els.searchInput.value.trim();
      state.page = 1;
      loadContractors();
    }, 250);
  });

  els.statusFilter.addEventListener("change", () => {
    state.status = els.statusFilter.value;
    state.page = 1;
    loadContractors();
  });

  els.specialtyFilter.addEventListener("change", () => {
    state.specialty = els.specialtyFilter.value;
    state.page = 1;
    loadContractors();
  });

  els.taxFilter.addEventListener("change", () => {
    state.taxClassification = els.taxFilter.value;
    state.page = 1;
    loadContractors();
  });

  els.sortSelect.addEventListener("change", () => {
    const [sortBy, sortOrder] = els.sortSelect.value.split(":");
    state.sortBy = sortBy;
    state.sortOrder = sortOrder;
    state.page = 1;
    loadContractors();
  });

  els.pageSizeSelect.addEventListener("change", () => {
    state.pageSize = Number(els.pageSizeSelect.value);
    state.page = 1;
    loadContractors();
  });

  els.resetFiltersBtn.addEventListener("click", () => {
    state.q = "";
    state.status = "";
    state.specialty = "";
    state.taxClassification = "";
    state.sortBy = "id";
    state.sortOrder = "asc";
    state.page = 1;
    els.searchInput.value = "";
    els.statusFilter.value = "";
    els.specialtyFilter.value = "";
    els.taxFilter.value = "";
    els.sortSelect.value = "id:asc";
    loadContractors();
  });

  els.prevPageBtn.addEventListener("click", () => {
    if (state.page > 1) {
      state.page -= 1;
      loadContractors();
    }
  });

  els.nextPageBtn.addEventListener("click", () => {
    if (state.page < state.totalPages) {
      state.page += 1;
      loadContractors();
    }
  });

  els.addContractorBtn.addEventListener("click", () => openModal(null));
  els.form.addEventListener("submit", handleSave);

  els.modal.addEventListener("click", (event) => {
    if (event.target.dataset.closeModal === "true") {
      closeModal();
    }
  });

  els.tableBody.addEventListener("click", (event) => {
    const btn = event.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    if (btn.dataset.action === "edit") {
      const contractor = state.items.find((item) => item.id === id);
      if (contractor) openModal(contractor);
    } else if (btn.dataset.action === "delete") {
      handleDelete(id);
    }
  });
}

wireEvents();
Promise.all([loadStats(), loadContractors()]);
