const esc = (s) =>
  String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

const state = {
  tab: "overview",
  data: { projects: [], skills: [], experience: [], education: [], certifications: [], messages: [] },
  charts: {},
  editing: { resource: null, id: null },
};

const SCHEMAS = {
  projects: [
    { name: "title", label: "Title", type: "text", req: true, col: 8 },
    { name: "category", label: "Category", type: "select", options: ["AI", "Machine Learning", "Data Science", "Python", "Web Development"], col: 4 },
    { name: "description", label: "Description", type: "textarea", req: true, col: 12 },
    { name: "tech_stack", label: "Tech Stack (comma separated)", type: "text", col: 8 },
    { name: "display_order", label: "Order", type: "number", col: 2 },
    { name: "is_featured", label: "Featured", type: "checkbox", col: 2 },
    { name: "thumbnail_url", label: "Thumbnail URL", type: "text", col: 12 },
    { name: "github_url", label: "GitHub URL", type: "text", col: 6 },
    { name: "live_url", label: "Live Demo URL", type: "text", col: 6 },
  ],
  skills: [
    { name: "name", label: "Skill Name", type: "text", req: true, col: 6 },
    { name: "category", label: "Category", type: "select", options: ["Programming", "Data Science", "Machine Learning", "Statistics", "Data Visualization", "Web Development", "Databases and Tools"], col: 6 },
    { name: "icon", label: "Bootstrap Icon Class", type: "text", placeholder: "bi-cpu", col: 8 },
    { name: "display_order", label: "Order", type: "number", col: 4 },
  ],
  experience: [
    { name: "role", label: "Role", type: "text", req: true, col: 6 },
    { name: "company", label: "Company", type: "text", req: true, col: 6 },
    { name: "location", label: "Location", type: "text", col: 5 },
    { name: "period", label: "Period", type: "text", req: true, placeholder: "2024 – Present", col: 5 },
    { name: "display_order", label: "Order", type: "number", col: 2 },
    { name: "description", label: "Description", type: "textarea", col: 12 },
    { name: "highlights", label: "Highlights (separate with | )", type: "textarea", col: 12 },
  ],
  education: [
    { name: "degree", label: "Degree", type: "text", req: true, col: 12 },
    { name: "institution", label: "Institution", type: "text", req: true, col: 6 },
    { name: "location", label: "Location", type: "text", col: 6 },
    { name: "period", label: "Period", type: "text", req: true, col: 8 },
    { name: "display_order", label: "Order", type: "number", col: 4 },
    { name: "description", label: "Description", type: "textarea", col: 12 },
  ],
  certifications: [
    { name: "title", label: "Certificate Title", type: "text", req: true, col: 8 },
    { name: "issue_date", label: "Issue Date", type: "text", placeholder: "2024", col: 4 },
    { name: "issuer", label: "Issuer", type: "text", req: true, col: 6 },
    { name: "credential_id", label: "Credential ID", type: "text", col: 6 },
    { name: "credential_url", label: "Credential URL", type: "text", col: 6 },
    { name: "image_url", label: "Image URL", type: "text", col: 6 },
    { name: "description", label: "Description", type: "textarea", col: 10 },
    { name: "display_order", label: "Order", type: "number", col: 2 },
  ],
};

const toast = (msg, type = "success") => {
  const box = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast-item ${type}`;
  el.innerHTML = `<i class="bi ${type === "success" ? "bi-check-circle-fill text-success" : "bi-exclamation-triangle-fill text-danger"}"></i><span>${esc(msg)}</span>`;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3500);
};

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: opts.body instanceof FormData ? {} : { "Content-Type": "application/json" },
    ...opts,
  });
  if (res.status === 401) {
    window.location.href = "/admin/login";
    throw new Error("Unauthorized");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

window.switchTab = (tab) => {
  state.tab = tab;
  document.querySelectorAll(".admin-nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".admin-section").forEach((s) => s.classList.toggle("active", s.id === `tab-${tab}`));
  const titles = {
    overview: "Dashboard Overview",
    projects: "Manage Projects",
    skills: "Manage Skills",
    experience: "Manage Experience",
    education: "Manage Education",
    certifications: "Manage Certifications",
    messages: "Contact Messages",
    profile: "Profile & Asset Uploads",
  };
  document.getElementById("pageTitle").textContent = titles[tab] || "Dashboard";
  document.getElementById("quickAddBtn").classList.toggle("d-none", !SCHEMAS[tab]);
  document.getElementById("adminSidebar").classList.remove("open");
};

document.querySelectorAll(".admin-nav-btn").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
document.getElementById("sidebarToggle")?.addEventListener("click", () => document.getElementById("adminSidebar").classList.toggle("open"));
document.getElementById("quickAddBtn")?.addEventListener("click", () => {
  if (SCHEMAS[state.tab]) openEntityModal(state.tab);
});

const renderKPIs = (c) => {
  const cards = [
    ["Projects", c.projects, "bi-kanban"],
    ["Featured", c.featured, "bi-star-fill"],
    ["Skills", c.skills, "bi-cpu"],
    ["Certifications", c.certifications, "bi-patch-check"],
    ["Experience", c.experience, "bi-briefcase"],
    ["Unread Messages", c.unread, "bi-envelope-exclamation"],
  ];
  document.getElementById("kpiGrid").innerHTML = cards.map(([label, val, icon]) => `
    <div class="kpi-card">
      <div class="d-flex justify-content-between align-items-start">
        <div>
          <div class="kpi-value gradient-text">${val}</div>
          <div class="kpi-label">${label}</div>
        </div>
        <i class="bi ${icon} fs-4 text-info opacity-75"></i>
      </div>
    </div>
  `).join("");
  const badge = document.getElementById("unreadBadge");
  badge.textContent = c.unread;
  badge.classList.toggle("d-none", !c.unread);
};

const renderCharts = (stats) => {
  const cats = [...new Set([...Object.keys(stats.projects_by_category), ...Object.keys(stats.skills_by_category)])];
  if (state.charts.cat) state.charts.cat.destroy();
  state.charts.cat = new Chart(document.getElementById("categoryChart"), {
    type: "bar",
    data: {
      labels: cats,
      datasets: [
        {
          label: "Projects",
          data: cats.map((k) => stats.projects_by_category[k] || 0),
          backgroundColor: "rgba(59, 130, 246, 0.78)",
          borderRadius: 6,
        },
        {
          label: "Skills",
          data: cats.map((k) => stats.skills_by_category[k] || 0),
          backgroundColor: "rgba(139, 92, 246, 0.75)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#A0A9C0" } } },
      scales: {
        x: { ticks: { color: "#A0A9C0" }, grid: { color: "rgba(255,255,255,0.05)" } },
        y: { beginAtZero: true, ticks: { color: "#A0A9C0", precision: 0 }, grid: { color: "rgba(255,255,255,0.06)" } },
      },
    },
  });

  if (state.charts.msg) state.charts.msg.destroy();
  state.charts.msg = new Chart(document.getElementById("messagesChart"), {
    type: "doughnut",
    data: {
      labels: ["Unread", "Read"],
      datasets: [{
        data: [stats.messages_status.Unread || 0, stats.messages_status.Read || 0],
        backgroundColor: ["#06B6D4", "#3B82F6"],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom", labels: { color: "#A0A9C0" } } },
    },
  });
};

const renderTable = (resource, filter = "") => {
  const q = filter.toLowerCase();
  const rows = (state.data[resource] || []).filter((r) => JSON.stringify(r).toLowerCase().includes(q));
  const box = document.getElementById(`table-${resource}`);
  if (!box) return;

  if (!rows.length) {
    box.innerHTML = `<div class="text-center text-secondary py-4">No records found.</div>`;
    return;
  }

  const actions = (id) => `
    <div class="d-flex gap-1">
      <button class="btn-glass py-1 px-2 small" onclick="openEntityModal('${resource}', ${id})" title="Edit"><i class="bi bi-pencil"></i></button>
      <button class="btn-glass py-1 px-2 small text-danger" onclick="deleteEntity('${resource}', ${id})" title="Delete"><i class="bi bi-trash"></i></button>
    </div>
  `;

  if (resource === "projects") {
    box.innerHTML = `<table class="admin-table"><thead><tr><th>Title</th><th>Category</th><th>Featured</th><th>Tech</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td class="fw-semibold">${esc(r.title)}</td><td><span class="tech-badge">${esc(r.category)}</span></td><td>${r.is_featured ? '<span class="text-info"><i class="bi bi-star-fill"></i> Yes</span>' : "No"}</td><td class="small text-secondary">${esc(r.tech_stack)}</td><td>${actions(r.id)}</td></tr>`).join("")}
    </tbody></table>`;
  } else if (resource === "skills") {
    box.innerHTML = `<table class="admin-table"><thead><tr><th>Skill</th><th>Category</th><th>Icon</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td class="fw-semibold"><i class="bi ${esc(r.icon)} text-info me-2"></i>${esc(r.name)}</td><td><span class="tech-badge">${esc(r.category)}</span></td><td class="small text-secondary"><code>${esc(r.icon)}</code></td><td>${actions(r.id)}</td></tr>`).join("")}
    </tbody></table>`;
  } else if (resource === "experience") {
    box.innerHTML = `<table class="admin-table"><thead><tr><th>Role</th><th>Company</th><th>Period</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td class="fw-semibold">${esc(r.role)}</td><td>${esc(r.company)}</td><td class="small text-info">${esc(r.period)}</td><td>${actions(r.id)}</td></tr>`).join("")}
    </tbody></table>`;
  } else if (resource === "education") {
    box.innerHTML = `<table class="admin-table"><thead><tr><th>Degree</th><th>Institution</th><th>Period</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td class="fw-semibold">${esc(r.degree)}</td><td>${esc(r.institution)}</td><td class="small text-info">${esc(r.period)}</td><td>${actions(r.id)}</td></tr>`).join("")}
    </tbody></table>`;
  } else if (resource === "certifications") {
    box.innerHTML = `<table class="admin-table"><thead><tr><th>Title</th><th>Issuer</th><th>Date</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td class="fw-semibold">${esc(r.title)}</td><td>${esc(r.issuer)}</td><td class="small text-secondary">${esc(r.issue_date)}</td><td>${actions(r.id)}</td></tr>`).join("")}
    </tbody></table>`;
  } else if (resource === "messages") {
    document.getElementById("messagesCountLabel").textContent = `${rows.length} message(s)`;
    box.innerHTML = `<table class="admin-table"><thead><tr><th>From</th><th>Subject &amp; Message</th><th>Status</th><th>Actions</th></tr></thead><tbody>
      ${rows.map((r) => `<tr>
        <td><div class="fw-semibold">${esc(r.name)}</div><div class="small text-secondary">${esc(r.email)}</div></td>
        <td><div class="fw-semibold small">${esc(r.subject)}</div><div class="small text-secondary">${esc(r.message)}</div></td>
        <td>${r.is_read ? '<span class="tech-badge">Read</span>' : '<span class="tech-badge" style="border-color:#06b6d4;color:#67e8f9;">Unread</span>'}</td>
        <td><div class="d-flex gap-1">
          <button class="btn-glass py-1 px-2 small" onclick="toggleRead(${r.id}, ${r.is_read ? 0 : 1})" title="Toggle read"><i class="bi ${r.is_read ? "bi-envelope" : "bi-envelope-open"}"></i></button>
          <button class="btn-glass py-1 px-2 small text-danger" onclick="deleteMsg(${r.id})" title="Delete"><i class="bi bi-trash"></i></button>
        </div></td>
      </tr>`).join("")}
    </tbody></table>`;
  }
};

document.querySelectorAll("[data-search]").forEach((inp) => {
  inp.addEventListener("input", () => renderTable(inp.dataset.search, inp.value));
});

const modalInstance = new bootstrap.Modal(document.getElementById("entityModal"));

window.openEntityModal = (resource, id = null) => {
  state.editing = { resource, id };
  const schema = SCHEMAS[resource];
  const existing = id ? (state.data[resource] || []).find((x) => x.id === id) : {};
  document.getElementById("entityModalTitle").textContent = `${id ? "Edit" : "Add"} ${resource.slice(0, 1).toUpperCase() + resource.slice(1)}`;
  document.getElementById("entityFormFields").innerHTML = schema.map((f) => {
    const val = existing?.[f.name] ?? (f.type === "number" ? 0 : "");
    if (f.type === "select") {
      return `<div class="col-md-${f.col}"><label class="form-label small text-secondary">${f.label}</label>
        <select class="form-select-futuristic" name="${f.name}">${f.options.map((o) => `<option value="${esc(o)}" ${val === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>`;
    }
    if (f.type === "textarea") {
      return `<div class="col-md-${f.col}"><label class="form-label small text-secondary">${f.label}</label>
        <textarea class="form-control-futuristic" name="${f.name}" rows="3" ${f.req ? "required" : ""}>${esc(val)}</textarea></div>`;
    }
    if (f.type === "checkbox") {
      return `<div class="col-md-${f.col} d-flex align-items-end pb-2"><div class="form-check">
        <input class="form-check-input" type="checkbox" name="${f.name}" id="chk-${f.name}" ${val ? "checked" : ""}>
        <label class="form-check-label small" for="chk-${f.name}">${f.label}</label></div></div>`;
    }
    return `<div class="col-md-${f.col}"><label class="form-label small text-secondary">${f.label}</label>
      <input class="form-control-futuristic" type="${f.type}" name="${f.name}" value="${esc(val)}" placeholder="${esc(f.placeholder || "")}" ${f.req ? "required" : ""}></div>`;
  }).join("");
  modalInstance.show();
};

document.getElementById("entityForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const { resource, id } = state.editing;
  const payload = {};
  SCHEMAS[resource].forEach((f) => {
    const el = e.target.elements[f.name];
    payload[f.name] = f.type === "checkbox" ? (el.checked ? 1 : 0) : el.value;
  });
  try {
    await api(id ? `/api/admin/${resource}/${id}` : `/api/admin/${resource}`, {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    modalInstance.hide();
    toast(`${id ? "Updated" : "Added"} successfully! Live site synced.`); notifySiteUpdated();
    await refreshAll();
  } catch (err) {
    toast(err.message, "error");
  }
});

window.deleteEntity = async (resource, id) => {
  if (!confirm("Delete this item?")) return;
  try {
    await api(`/api/admin/${resource}/${id}`, { method: "DELETE" });
    toast("Deleted successfully! Live site synced."); notifySiteUpdated();
    await refreshAll();
  } catch (err) {
    toast(err.message, "error");
  }
};

window.toggleRead = async (id, is_read) => {
  try {
    await api(`/api/admin/messages/${id}/read`, { method: "PUT", body: JSON.stringify({ is_read }) });
    await refreshAll();
  } catch (err) {
    toast(err.message, "error");
  }
};

window.deleteMsg = async (id) => {
  if (!confirm("Delete this message?")) return;
  try {
    await api(`/api/admin/messages/${id}`, { method: "DELETE" });
    toast("Message deleted.");
    await refreshAll();
  } catch (err) {
    toast(err.message, "error");
  }
};

// Profile form
document.getElementById("profileForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  try {
    await api("/api/admin/profile", { method: "PUT", body: JSON.stringify(payload) });
    toast("Profile updated! Live site synced."); notifySiteUpdated();
  } catch (err) {
    toast(err.message, "error");
  }
});

// Asset Upload
document.getElementById("uploadAssetBtn").addEventListener("click", async () => {
  const input = document.getElementById("assetFileInput");
  const out = document.getElementById("uploadResult");
  if (!input.files.length) return toast("Select a file first.", "error");
  const fd = new FormData();
  fd.append("file", input.files[0]);
  try {
    const res = await api("/api/admin/upload", { method: "POST", body: fd });
    const isPdf = /\.pdf(\?|$)/i.test(res.url);
    out.innerHTML = `<div class="p-2 rounded-3 d-grid gap-2" style="background:var(--bg-secondary);border:1px solid var(--border-subtle);">
      <div class="text-success fw-semibold"><i class="bi bi-check-circle"></i> Uploaded!</div>
      ${isPdf ? "" : `<img src="${esc(res.url)}" alt="Uploaded preview" class="img-fluid rounded-2" style="max-height:140px;object-fit:cover;">`}
      <code class="small user-select-all text-break">${esc(res.url)}</code>
      <div class="d-flex flex-wrap gap-1">
        ${isPdf
          ? `<button type="button" class="btn-glow py-1 px-2 small" data-apply-field="resume_url"><i class="bi bi-file-earmark-pdf"></i> Set as Resume</button>`
          : `<button type="button" class="btn-glow py-1 px-2 small" data-apply-field="profile_image"><i class="bi bi-person-circle"></i> Set as Profile Photo</button>`}
        <button type="button" class="btn-glass py-1 px-2 small" data-copy-url="${esc(res.url)}"><i class="bi bi-clipboard"></i> Copy URL</button>
      </div>
    </div>`;
    out.querySelector("[data-apply-field]")?.addEventListener("click", async (ev) => {
      const field = ev.currentTarget.dataset.applyField;
      const pf = document.getElementById("profileForm");
      if (!pf || !pf.elements[field]) return;
      pf.elements[field].value = res.url;
      const fd = new FormData(pf);
      try {
        await api("/api/admin/profile", { method: "PUT", body: JSON.stringify(Object.fromEntries(fd.entries())) });
        notifySiteUpdated();
        toast(field === "resume_url" ? "Resume updated on live site!" : "Profile photo updated on live site!");
      } catch (err) {
        toast(err.message, "error");
      }
    });
    out.querySelector("[data-copy-url]")?.addEventListener("click", async (ev) => {
      try {
        await navigator.clipboard.writeText(ev.currentTarget.dataset.copyUrl);
        toast("URL copied!");
      } catch (_) {
        toast("Select and copy the URL manually.", "error");
      }
    });
    toast("File uploaded!");
    input.value = "";
  } catch (err) {
    toast(err.message, "error");
  }
});

async function refreshAll() {
  const [stats, projects, skills, experience, education, certifications, messages, profile] = await Promise.all([
    api("/api/admin/stats"),
    api("/api/admin/projects"),
    api("/api/admin/skills"),
    api("/api/admin/experience"),
    api("/api/admin/education"),
    api("/api/admin/certifications"),
    api("/api/admin/messages"),
    api("/api/admin/profile"),
  ]);
  Object.assign(state.data, { projects, skills, experience, education, certifications, messages });
  renderKPIs(stats.counts);
  renderCharts(stats);
  ["projects", "skills", "experience", "education", "certifications", "messages"].forEach((r) => { const inp = document.querySelector(`[data-search="${r}"]`); renderTable(r, inp ? inp.value : ""); });

  const recent = messages.slice(0, 4);
  document.getElementById("recentMessagesBox").innerHTML = recent.length
    ? `<table class="admin-table"><thead><tr><th>From</th><th>Subject</th><th>Status</th></tr></thead><tbody>
        ${recent.map((m) => `<tr><td>${esc(m.name)}</td><td class="small text-secondary">${esc(m.subject)}</td><td>${m.is_read ? "Read" : '<span class="text-info">Unread</span>'}</td></tr>`).join("")}
      </tbody></table>`
    : `<div class="text-secondary small py-2">No contact messages yet.</div>`;

  const pf = document.getElementById("profileForm");
  Object.entries(profile || {}).forEach(([k, v]) => {
    if (pf.elements[k]) pf.elements[k].value = v ?? "";
  });
}

refreshAll().catch((e) => toast(e.message, "error"));

const notifySiteUpdated = () => {
  try { localStorage.setItem("portfolio_updated", String(Date.now())); } catch (_) {}
};

const origRefresh = refreshAll;
refreshAll = async function () {
  await origRefresh();
};

document.getElementById("changePasswordForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  if (payload.new_password !== payload.confirm_password) {
    return toast("New passwords do not match.", "error");
  }
  try {
    const res = await api("/api/admin/change-password", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    e.target.reset();
    toast(res.message || "Password updated!");
  } catch (err) {
    toast(err.message, "error");
  }
});