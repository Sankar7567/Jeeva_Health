import { apiFetch, getToken, setToken } from "./api.js";
import { t } from "./i18n.js";
import { renderPatientPortal } from "./patient.js";
import { renderClinicianPortal } from "./clinician.js";
import { renderAdminPortal } from "./admin.js";

const state = {
  user: null,
  systemStatus: null,
  theme: localStorage.getItem("jc_theme") || "light",
  lang: localStorage.getItem("jc_lang") || "en",
  tab: null,
  activeProfileId: localStorage.getItem("jc_profile_id") || null,
  profiles: [],
  authMode: "login",
  authNotice: "",
  error: "",
};

document.documentElement.setAttribute("data-theme", state.theme);

export function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function statusBadge(status) {
  const clsMap = {
    clinician_verified: "badge-ok",
    patient_confirmed: "badge-info",
    patient_entered: "badge-info",
    ai_extracted: "badge-warn",
    unverified: "badge-warn",
    conflicting: "badge-danger",
    historical: "badge-neutral",
  };
  return `<span class="badge ${clsMap[status] || "badge-neutral"}">${escapeHtml(status)}</span>`;
}

async function loadInitial() {
  try {
    state.systemStatus = await apiFetch("/system/status");
  } catch {
    state.systemStatus = { ai: { ai_available: false, reason: "Backend unreachable" } };
  }
  if (getToken()) {
    try {
      state.user = await apiFetch("/auth/me");
      if (state.user.role === "patient") {
        state.profiles = await apiFetch("/profiles");
        if (!state.activeProfileId || !state.profiles.some((p) => p.id === state.activeProfileId)) {
          state.activeProfileId = state.profiles[0]?.id || null;
        }
        if (!state.tab) state.tab = "overview";
      } else if (state.user.role === "clinician") {
        state.tab = state.tab || "clinician_shares";
      } else {
        state.tab = state.tab || "admin_users";
      }
    } catch {
      state.user = null;
      setToken(null);
    }
  }
  render();
}

function renderTopbar() {
  const aiAvail = state.systemStatus?.ai?.ai_available;
  const aiModel = state.systemStatus?.ai?.model || "";
  const aiLabel = aiAvail ? `${t(state.lang, "ai_online")}: ${aiModel}` : t(state.lang, "ai_offline");

  return `
    <header class="topbar">
      <div class="brand">
        <img src="/favicon.svg" alt="JeevaCare" width="28" height="28" style="border-radius:7px;" />
        <span>${t(state.lang, "app_title")}</span>
        <span class="badge ${aiAvail ? "badge-ok" : "badge-warn"}">${escapeHtml(aiLabel)}</span>
      </div>
      <div class="topbar-controls">
        <button class="btn btn-sm" id="btn-lang">${state.lang === "en" ? "తెలుగు" : "English"}</button>
        <button class="btn btn-sm" id="btn-theme">${state.theme === "light" ? "Dark" : "Light"}</button>
        ${
          state.user
            ? `<span class="muted">${escapeHtml(state.user.full_name)} (${escapeHtml(state.user.role)})</span>
               <button class="btn btn-sm" id="btn-logout">${t(state.lang, "logout")}</button>`
            : ""
        }
      </div>
    </header>
  `;
}

function renderAuth() {
  return `
    ${renderTopbar()}
    <div class="auth-wrap">
      <div class="card">
        <h2>${state.authMode === "login" ? t(state.lang, "login") : t(state.lang, "register")}</h2>
        <p class="muted">${t(state.lang, "subtitle")}</p>
        ${state.error ? `<div class="alert alert-danger">${escapeHtml(state.error)}</div>` : ""}
        ${state.authNotice ? `<div class="alert alert-info">${escapeHtml(state.authNotice)}</div>` : ""}
        <form id="auth-form">
          ${
            state.authMode === "register"
              ? `<label>Full Name</label><input name="full_name" required placeholder="e.g. Ramesh Rao" />`
              : ""
          }
          <label>Email</label>
          <input name="email" type="email" required placeholder="patient@jeevacare.local" />
          <label>Password</label>
          <input name="password" type="password" required minlength="8" placeholder="Minimum 8 characters" />
          <button class="btn btn-primary" style="width:100%" type="submit">
            ${state.authMode === "login" ? t(state.lang, "login") : t(state.lang, "register")}
          </button>
        </form>
        <div style="margin-top:0.75rem;text-align:center;">
          <button class="btn btn-sm" id="btn-toggle-auth">
            ${state.authMode === "login" ? "Need an account? Register" : "Already registered? Sign In"}
          </button>
        </div>
        <hr style="border:none;border-top:1px solid var(--border);margin:1rem 0;" />
        <div class="muted" style="font-size:0.8rem;">
          <strong>Demo Accounts (Synthetic Data):</strong><br/>
          Patient: <code>patient@jeevacare.local</code> / <code>DemoPatient@123</code><br/>
          Clinician: <code>clinician@jeevacare.local</code> / <code>DemoClinician@123</code><br/>
          Admin: <code>admin@jeevacare.local</code> / <code>DemoAdmin@123</code>
        </div>
      </div>
    </div>
  `;
}

export async function render() {
  const root = document.getElementById("app");
  if (!state.user) {
    root.innerHTML = renderAuth();
    bindGlobalControls();
    document.getElementById("btn-toggle-auth")?.addEventListener("click", () => {
      state.authMode = state.authMode === "login" ? "register" : "login";
      state.error = "";
      render();
    });
    document.getElementById("auth-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      state.error = "";
      state.authNotice = "";
      const fd = new FormData(e.target);
      try {
        if (state.authMode === "login") {
          const res = await apiFetch("/auth/login", {
            method: "POST",
            body: JSON.stringify({ email: fd.get("email"), password: fd.get("password") }),
          });
          setToken(res.access_token);
        } else {
          const res = await apiFetch("/auth/register", {
            method: "POST",
            body: JSON.stringify({
              full_name: fd.get("full_name"),
              email: fd.get("email"),
              password: fd.get("password"),
              preferred_language: state.lang,
            }),
          });
          setToken(res.access_token);
          state.authNotice = `Save your local recovery code: ${res.recovery_code}`;
        }
        state.tab = null;
        await loadInitial();
      } catch (err) {
        state.error = err.message;
        render();
      }
    });
    return;
  }

  let navItems = [];
  if (state.user.role === "patient") {
    navItems = [
      ["overview", t(state.lang, "nav_overview")],
      ["profiles", t(state.lang, "nav_profiles")],
      ["documents", t(state.lang, "nav_documents")],
      ["timeline", t(state.lang, "nav_timeline")],
      ["insights", t(state.lang, "nav_insights")],
      ["companion", t(state.lang, "nav_companion")],
      ["reminders", t(state.lang, "nav_reminders")],
      ["sharing", t(state.lang, "nav_sharing")],
    ];
  } else if (state.user.role === "clinician") {
    navItems = [["clinician_shares", t(state.lang, "nav_clinician")]];
  } else {
    navItems = [
      ["admin_users", t(state.lang, "nav_admin_users")],
      ["admin_audit", t(state.lang, "nav_admin_audit")],
      ["admin_system", t(state.lang, "nav_admin_system")],
    ];
  }

  root.innerHTML = `
    ${renderTopbar()}
    <div class="layout">
      <aside class="sidebar">
        ${navItems
          .map(
            ([id, label]) =>
              `<button class="nav-btn ${state.tab === id ? "active" : ""}" data-tab="${id}">${escapeHtml(label)}</button>`
          )
          .join("")}
      </aside>
      <main class="main" id="main-content">
        <div class="muted">Loading...</div>
      </main>
    </div>
  `;

  bindGlobalControls();
  document.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.tab = btn.dataset.tab;
      render();
    });
  });

  const main = document.getElementById("main-content");
  if (state.user.role === "patient") {
    await renderPatientPortal(main, state, { render, reload: loadInitial });
  } else if (state.user.role === "clinician") {
    await renderClinicianPortal(main, state, { render });
  } else {
    await renderAdminPortal(main, state, { render, reload: loadInitial });
  }
}

function bindGlobalControls() {
  document.getElementById("btn-theme")?.addEventListener("click", () => {
    state.theme = state.theme === "light" ? "dark" : "light";
    localStorage.setItem("jc_theme", state.theme);
    document.documentElement.setAttribute("data-theme", state.theme);
    render();
  });
  document.getElementById("btn-lang")?.addEventListener("click", () => {
    state.lang = state.lang === "en" ? "te" : "en";
    localStorage.setItem("jc_lang", state.lang);
    render();
  });
  document.getElementById("btn-logout")?.addEventListener("click", async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {}
    setToken(null);
    state.user = null;
    state.profiles = [];
    render();
  });
}

loadInitial();
