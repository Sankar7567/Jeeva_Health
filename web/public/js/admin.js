import { apiFetch } from "./api.js";
import { escapeHtml } from "./app.js";

export async function renderAdminPortal(main, state, hooks) {
  if (state.tab === "admin_users") {
    const users = await apiFetch("/admin/users");
    main.innerHTML = `
      <div class="card">
        <h2>User & Role Management</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              ${users
                .map(
                  (u) => `<tr>
                    <td>${escapeHtml(u.full_name)}</td>
                    <td>${escapeHtml(u.email)}</td>
                    <td><span class="badge badge-neutral">${escapeHtml(u.role)}</span></td>
                    <td><span class="badge ${u.is_active ? "badge-ok" : "badge-danger"}">${u.is_active ? "Active" : "Inactive"}</span></td>
                    <td>
                      <button class="btn btn-sm" data-toggle-user="${u.id}" data-active="${u.is_active ? "0" : "1"}">
                        ${u.is_active ? "Deactivate" : "Activate"}
                      </button>
                    </td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
    document.querySelectorAll("[data-toggle-user]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/admin/users/${b.dataset.toggleUser}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: b.dataset.active === "1" }),
        });
        hooks.render();
      });
    });
    return;
  }

  if (state.tab === "admin_audit") {
    const logs = await apiFetch("/admin/audit-logs?limit=100");
    main.innerHTML = `
      <div class="card">
        <h2>Audit Logs (Latest 100)</h2>
        <p class="muted">Sensitive credentials, tokens, and raw medical document text are excluded from logs.</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Time</th><th>Actor Role</th><th>Action</th><th>Resource</th><th>Outcome</th></tr></thead>
            <tbody>
              ${logs
                .map(
                  (l) => `<tr>
                    <td>${escapeHtml(l.created_at.slice(0, 19))}</td>
                    <td>${escapeHtml(l.actor_role)}</td>
                    <td><code>${escapeHtml(l.action)}</code></td>
                    <td>${escapeHtml(l.resource_type)}</td>
                    <td><span class="badge ${l.outcome === "success" ? "badge-ok" : "badge-danger"}">${escapeHtml(l.outcome)}</span></td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
    return;
  }

  const metrics = await apiFetch("/admin/system-metrics");
  main.innerHTML = `
    <div class="grid-3">
      <div class="card"><h3>Users</h3><div style="font-size:1.5rem;font-weight:700;">${metrics.counts.users}</div></div>
      <div class="card"><h3>Patient Profiles</h3><div style="font-size:1.5rem;font-weight:700;">${metrics.counts.profiles}</div></div>
      <div class="card"><h3>Records / Docs</h3><div style="font-size:1.5rem;font-weight:700;">${metrics.counts.health_records} / ${metrics.counts.documents}</div></div>
    </div>
    <div class="card">
      <h3>Local AI & Storage Control</h3>
      <p><strong>Free Local Disk:</strong> ${metrics.storage.free_gb} GB / ${metrics.storage.total_gb} GB</p>
      <p><strong>AI Status:</strong> ${metrics.ai.ai_available ? "Available" : `Unavailable (${escapeHtml(metrics.ai.reason || "Disabled")})`}</p>
      <form id="form-ai-settings" class="row">
        <select name="ai_enabled" style="width:auto;margin:0;">
          <option value="true" ${metrics.ai.ai_enabled ? "selected" : ""}>AI Enabled</option>
          <option value="false" ${!metrics.ai.ai_enabled ? "selected" : ""}>AI Disabled (Fallback Only)</option>
        </select>
        <input name="ollama_model" value="${escapeHtml(metrics.ai.model)}" style="width:220px;margin:0;" />
        <button class="btn btn-primary" type="submit">Save Settings</button>
      </form>
    </div>
  `;
  document.getElementById("form-ai-settings")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await apiFetch("/admin/settings", {
      method: "PATCH",
      body: JSON.stringify({
        ai_enabled: fd.get("ai_enabled") === "true",
        ollama_model: fd.get("ollama_model"),
      }),
    });
    await hooks.reload();
  });
}
