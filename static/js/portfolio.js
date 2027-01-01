(() => {
  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let allCerts = [];

  const toast = (msg, type = "success") => {
    const box = document.getElementById("toastContainer");
    if (!box) return;
    const el = document.createElement("div");
    el.className = `toast-item ${type}`;
    el.innerHTML = `<i class="bi ${type === "success" ? "bi-check-circle-fill text-success" : "bi-exclamation-triangle-fill text-danger"}"></i><span>${esc(msg)}</span>`;
    box.appendChild(el);
    setTimeout(() => el.remove(), 3800);
  };

  // Theme Toggle
  const root = document.documentElement;
  const themeBtn = document.getElementById("themeToggle");
  const themeIcon = document.getElementById("themeIcon");
  const applyTheme = (t) => {
    root.setAttribute("data-theme", t);
    localStorage.setItem("portfolio_theme", t);
    if (themeIcon) themeIcon.className = t === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
  };
  applyTheme(localStorage.getItem("portfolio_theme") || "dark");
  themeBtn?.addEventListener("click", () => applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark"));

  // Mobile Menu
  const menuBtn = document.getElementById("mobileMenuBtn");
  const drawer = document.getElementById("mobileDrawer");
  menuBtn?.addEventListener("click", () => {
    const open = drawer.classList.toggle("open");
    menuBtn.setAttribute("aria-expanded", String(open));
  });
  drawer?.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => drawer.classList.remove("open")));

  // Footer Year
  const yr = document.getElementById("footerYear");
  if (yr) yr.textContent = new Date().getFullYear();

  // Typing Effect
  const typingEl = document.getElementById("typingText");
  const roles = ["Associate – Data Science", "AI/ML Developer", "Data Analytics", "Python Developer"];
  if (typingEl && !prefersReduced) {
    let rIdx = 0, cIdx = roles[0].length, deleting = true;
    const tick = () => {
      const word = roles[rIdx];
      if (deleting) {
        cIdx--;
        typingEl.textContent = word.slice(0, cIdx);
        if (cIdx === 0) {
          deleting = false;
          rIdx = (rIdx + 1) % roles.length;
          return setTimeout(tick, 360);
        }
        return setTimeout(tick, 45);
      } else {
        cIdx++;
        typingEl.textContent = word.slice(0, cIdx);
        if (cIdx === word.length) {
          deleting = true;
          return setTimeout(tick, 1800);
        }
        return setTimeout(tick, 85);
      }
    };
    setTimeout(tick, 1600);
  }

  // Scroll Reveal
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12 }
  );
  const observeReveals = () => document.querySelectorAll(".reveal:not(.is-visible)").forEach((el) => observer.observe(el));

  // Active Section Highlighting
  const sections = [...document.querySelectorAll("main section[id]")];
  const navAnchors = [...document.querySelectorAll("#navLinks a, #mobileDrawer a")];
  const updateActiveNav = () => {
    const pos = window.scrollY + 140;
    let current = "home";
    for (const s of sections) {
      if (pos >= s.offsetTop) current = s.id;
    }
    navAnchors.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${current}`));
  };
  window.addEventListener("scroll", updateActiveNav, { passive: true });

  // Counters
  const animateCounters = (stats) => {
    document.querySelectorAll("[data-counter]").forEach((el) => {
      const target = Number(stats[el.dataset.counter] || 0);
      if (prefersReduced || target === 0) {
        el.textContent = target;
        return;
      }
      let cur = 0;
      const step = Math.max(1, Math.ceil(target / 24));
      const timer = setInterval(() => {
        cur += step;
        if (cur >= target) {
          el.textContent = target;
          clearInterval(timer);
        } else {
          el.textContent = cur;
        }
      }, 36);
    });
  };

  // Renderers
  const catIcons = {
    Programming: "bi-code-slash",
    "Data Science": "bi-table",
    "Machine Learning": "bi-cpu",
    Statistics: "bi-graph-up-arrow",
    "Data Visualization": "bi-bar-chart-line",
    "Web Development": "bi-globe2",
    "Databases and Tools": "bi-database-fill",
  };

  const renderProfile = (p) => {
    if (!p) return;
    if (p.full_name) document.getElementById("heroName").textContent = p.full_name;
    if (p.availability_text) document.getElementById("heroStatus").textContent = p.availability_text;
    if (p.bio) {
      document.getElementById("heroBio").textContent = p.bio;
      document.getElementById("bentoBio").textContent = p.bio;
    }
    if (p.location) document.getElementById("bentoLocation").textContent = p.location;
    if (p.profile_image) document.getElementById("heroPortrait").src = p.profile_image;

    const resumeBtn = document.getElementById("resumeBtn");
    if (p.resume_url) {
      resumeBtn.href = p.resume_url;
      resumeBtn.setAttribute("download", "");
      resumeBtn.setAttribute("target", "_blank");
    }

    if (p.github_url) {
      ["heroGithub", "bentoGithubCard", "contactGithubLink"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.href = p.github_url;
      });
    }
    if (p.linkedin_url) {
      ["heroLinkedin", "contactLinkedinLink"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.href = p.linkedin_url;
      });
    }
    if (p.email) {
      document.getElementById("bentoEmail").textContent = p.email;
      document.getElementById("contactEmailText").textContent = p.email;
      document.getElementById("contactEmailLink").href = `mailto:${p.email}`;
      document.getElementById("heroEmailIcon").href = `mailto:${p.email}`;
    }

    const extras = document.getElementById("extraSocials");
    extras.innerHTML = "";
    if (p.twitter_url) extras.innerHTML += `<a href="${esc(p.twitter_url)}" target="_blank" rel="noopener" class="btn-glass py-2 px-3 small"><i class="bi bi-twitter-x"></i> X</a>`;
    if (p.kaggle_url) extras.innerHTML += `<a href="${esc(p.kaggle_url)}" target="_blank" rel="noopener" class="btn-glass py-2 px-3 small"><i class="bi bi-bar-chart-steps"></i> Kaggle</a>`;
  };

  const renderSkills = (skills) => {
    const preview = document.getElementById("bentoSkillsPreview");
    preview.innerHTML = skills.slice(0, 8).map((s) => `<span class="tech-badge"><i class="bi ${esc(s.icon || "bi-code")}"></i> ${esc(s.name)}</span>`).join("");

    const grouped = {};
    skills.forEach((s) => {
      (grouped[s.category] = grouped[s.category] || []).push(s);
    });

    const ordered = [
      "Programming", "Data Science", "Machine Learning", "Statistics",
      "Data Visualization", "Web Development", "Databases and Tools",
      ...Object.keys(grouped).filter((k) => ![
        "Programming", "Data Science", "Machine Learning", "Statistics",
        "Data Visualization", "Web Development", "Databases and Tools",
      ].includes(k)),
    ].filter((k, i, a) => grouped[k] && a.indexOf(k) === i);

    const grid = document.getElementById("skillsGrid");
    grid.innerHTML = ordered.map((cat) => `
      <div class="glass-card skill-cat-card reveal">
        <div class="skill-cat-head">
          <h3 class="skill-cat-title"><i class="bi ${catIcons[cat] || "bi-layers"} text-info"></i> ${esc(cat)}</h3>
          <span class="small text-secondary">${grouped[cat].length}</span>
        </div>
        <div class="skill-pills">
          ${grouped[cat].map((s) => `<span class="skill-pill"><i class="bi ${esc(s.icon || "bi-code")}"></i> ${esc(s.name)}</span>`).join("")}
        </div>
      </div>
    `).join("");
    observeReveals();
  };

  const renderProjects = (projects, updateBento = false) => {
    if (updateBento) {
      const feat = projects.filter((p) => p.is_featured).slice(0, 2);
      const list = feat.length ? feat : projects.slice(0, 2);
      document.getElementById("bentoFeaturedList").innerHTML = list.map((p) => `
        <a href="#projects" class="d-flex justify-content-between align-items-center p-2 px-3 rounded-3" style="background:var(--bg-secondary);border:1px solid var(--border-subtle);">
          <span class="fw-semibold small text-truncate me-2">${esc(p.title)}</span>
          <span class="tech-badge" style="font-size:0.7rem;">${esc(p.category)}</span>
        </a>
      `).join("");
    }

    const grid = document.getElementById("projectsGrid");
    if (!projects.length) {
      grid.innerHTML = `<div class="col-12 text-center text-secondary py-5" style="grid-column:1/-1;">No projects found in this category yet.</div>`;
      return;
    }

    const iconForCat = (c) => ({ AI: "bi-stars", "Machine Learning": "bi-cpu", "Data Science": "bi-graph-up-arrow", Python: "bi-filetype-py", "Web Development": "bi-window-stack" }[c] || "bi-code-square");

    grid.innerHTML = projects.map((p) => {
      const stack = (p.tech_stack || "").split(",").map((t) => t.trim()).filter(Boolean);
      const thumb = p.thumbnail_url
        ? `<img src="${esc(p.thumbnail_url)}" alt="${esc(p.title)}" loading="lazy">`
        : `<div class="project-thumb-placeholder"><i class="bi ${iconForCat(p.category)}"></i><div class="small mt-2 fw-semibold">${esc(p.category)}</div></div>`;
      return `
        <article class="glass-card project-card ${p.is_featured ? "featured" : ""} reveal">
          <div class="project-thumb">
            ${thumb}
            ${p.is_featured ? `<span class="featured-pill"><i class="bi bi-star-fill"></i> Featured</span>` : ""}
            <span class="cat-pill">${esc(p.category)}</span>
          </div>
          <div class="project-body">
            <h3>${esc(p.title)}</h3>
            <p>${esc(p.description)}</p>
            <div class="d-flex flex-wrap gap-1">
              ${stack.map((t) => `<span class="tech-badge">${esc(t)}</span>`).join("")}
            </div>
            <div class="project-actions">
              ${p.github_url ? `<a href="${esc(p.github_url)}" target="_blank" rel="noopener" class="btn-glass py-2 px-3 small"><i class="bi bi-github"></i> GitHub</a>` : ""}
              ${p.live_url ? `<a href="${esc(p.live_url)}" target="_blank" rel="noopener" class="btn-glow py-2 px-3 small"><i class="bi bi-box-arrow-up-right"></i> Live Demo</a>` : ""}
            </div>
          </div>
        </article>
      `;
    }).join("");
    observeReveals();
  };

  const renderTimeline = (exps, edus) => {
    if (exps.length) document.getElementById("bentoExpSummary").textContent = `${exps[0].role}`;
    if (edus.length) document.getElementById("bentoEduSummary").textContent = `${edus[0].institution}`;

    document.getElementById("experienceTimeline").innerHTML = exps.map((e) => {
      const bullets = (e.highlights || "").split("|").map((h) => h.trim()).filter(Boolean);
      return `
        <div class="timeline-item">
          <span class="timeline-marker"></span>
          <div class="glass-card timeline-card">
            <span class="timeline-period">${esc(e.period)}</span>
            <h4 class="h6 fw-bold mb-1">${esc(e.role)}</h4>
            <div class="small text-secondary mb-2"><i class="bi bi-building"></i> ${esc(e.company)}${e.location ? ` · ${esc(e.location)}` : ""}</div>
            ${e.description ? `<p class="small text-secondary mb-0">${esc(e.description)}</p>` : ""}
            ${bullets.length ? `<ul class="timeline-highlights">${bullets.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>` : ""}
          </div>
        </div>
      `;
    }).join("");

    document.getElementById("educationTimeline").innerHTML = edus.map((ed) => `
      <div class="timeline-item">
        <span class="timeline-marker"></span>
        <div class="glass-card timeline-card">
          <span class="timeline-period">${esc(ed.period)}</span>
          <h4 class="h6 fw-bold mb-1">${esc(ed.degree)}</h4>
          <div class="small text-secondary mb-2"><i class="bi bi-mortarboard"></i> ${esc(ed.institution)}${ed.location ? ` · ${esc(ed.location)}` : ""}</div>
          ${ed.description ? `<p class="small text-secondary mb-0">${esc(ed.description)}</p>` : ""}
        </div>
      </div>
    `).join("");
  };

  const renderCerts = (certs) => {
    allCerts = certs;
    document.getElementById("bentoCertPreview").innerHTML = certs.slice(0, 3).map((c) => `<span class="tech-badge"><i class="bi bi-award"></i> ${esc(c.issuer)}</span>`).join("");

    document.getElementById("certsGrid").innerHTML = certs.map((c, idx) => `
      <article class="glass-card cert-card reveal">
        <div class="cert-preview">
          ${c.image_url
            ? `<img src="${esc(c.image_url)}" alt="${esc(c.title)}" loading="lazy">`
            : `<div class="cert-preview-art"><i class="bi bi-patch-check-fill"></i><div class="small fw-semibold text-secondary mt-1">${esc(c.issue_date || "Verified")}</div></div>`}
        </div>
        <div class="cert-body">
          <h3>${esc(c.title)}</h3>
          <div class="small text-info mb-2">${esc(c.issuer)} ${c.issue_date ? `· ${esc(c.issue_date)}` : ""}</div>
          <p class="small text-secondary mb-3 flex-grow-1">${esc(c.description || "")}</p>
          <button type="button" class="btn-glass py-2 small w-100" data-cert-idx="${idx}"><i class="bi bi-eye"></i> View Certificate</button>
        </div>
      </article>
    `).join("");

    document.querySelectorAll("[data-cert-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const c = allCerts[Number(btn.dataset.certIdx)];
        if (!c) return;
        document.getElementById("certModalTitle").textContent = c.title;
        document.getElementById("certModalBody").innerHTML = `
          ${c.image_url ? `<img src="${esc(c.image_url)}" alt="${esc(c.title)}" class="img-fluid rounded-3 mb-3 w-100">` : ""}
          <p class="mb-1"><strong>Issuer:</strong> ${esc(c.issuer)}</p>
          ${c.issue_date ? `<p class="mb-1"><strong>Issued:</strong> ${esc(c.issue_date)}</p>` : ""}
          ${c.credential_id ? `<p class="mb-2"><strong>Credential ID:</strong> <code>${esc(c.credential_id)}</code></p>` : ""}
          ${c.description ? `<p class="text-secondary mb-0">${esc(c.description)}</p>` : ""}
        `;
        const link = document.getElementById("certModalLink");
        link.href = c.credential_url || "#";
        link.classList.toggle("d-none", !c.credential_url);
        new bootstrap.Modal(document.getElementById("certModal")).show();
      });
    });
    observeReveals();
  };

  // Live load from Flask API (no-cache so admin edits appear immediately)
  let currentCategory = "All";
  const loadPortfolio = () =>
    fetch(`/api/portfolio?t=${Date.now()}`, { cache: "no-store" })
      .then((r) => r.json())
      .then((data) => {
        renderProfile(data.profile);
        renderSkills(data.skills || []);
        const allProjects = data.projects || [];
        if (currentCategory === "All") {
          renderProjects(allProjects, true);
        } else {
          const filtered = allProjects.filter((p) => p.category.toLowerCase() === currentCategory.toLowerCase());
          renderProjects(allProjects, true);
          renderProjects(filtered, false);
        }
        renderTimeline(data.experience || [], data.education || []);
        renderCerts(data.certifications || []);
        animateCounters(data.stats || {});
      })
      .catch(() => toast("Could not load portfolio data from API.", "error"));

  loadPortfolio();

  // Auto-sync when edited in Admin Dashboard (even in another tab)
  window.addEventListener("storage", (e) => {
    if (e.key === "portfolio_updated") loadPortfolio();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") loadPortfolio();
  });

  // Category Filters
  document.querySelectorAll("#projectFilters .filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#projectFilters .filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const cat = btn.dataset.category; currentCategory = cat;
      fetch(`/api/projects?category=${encodeURIComponent(cat)}&t=${Date.now()}`, { cache: "no-store" })
        .then((r) => r.json())
        .then((rows) => renderProjects(rows, false))
        .catch(() => toast("Failed to filter projects.", "error"));
    });
  });

  // Contact Form
  const form = document.getElementById("contactForm");
  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = document.getElementById("contactSubmitBtn");
    const feedback = document.getElementById("contactFeedback");
    const payload = {
      name: document.getElementById("cName").value.trim(),
      email: document.getElementById("cEmail").value.trim(),
      subject: document.getElementById("cSubject").value.trim(),
      message: document.getElementById("cMessage").value.trim(),
    };
    submitBtn.disabled = true;
    feedback.textContent = "";
    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to send message.");
      feedback.innerHTML = `<span class="text-success"><i class="bi bi-check-circle-fill"></i> ${esc(data.message)}</span>`;
      toast("Message sent successfully!", "success");
      form.reset();
    } catch (err) {
      feedback.innerHTML = `<span class="text-danger"><i class="bi bi-exclamation-triangle-fill"></i> ${esc(err.message)}</span>`;
      toast(err.message, "error");
    } finally {
      submitBtn.disabled = false;
    }
  });

  observeReveals();
})();
