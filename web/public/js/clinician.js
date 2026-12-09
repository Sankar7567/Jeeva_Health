import { apiFetch } from "./api.js";
import { escapeHtml, statusBadge } from "./app.js";

let selectedPatientId = null;

export async function renderClinicianPortal(main, state, hooks) {
  const shares = await apiFetch("/clinician/shares");
  if (!shares.length) {
    main.innerHTML = `
      <div class="card">
        <h2>Clinician Portal (Consent-Scoped)</h2>
        <p class="muted">No patients have currently shared records with your account. Patients must explicitly grant time-limited consent before records appear here.</p>
      </div>
    `;
    return;
  }

  if (!selectedPatientId || !shares.some((s) => s.profile_id === selectedPatientId)) {
    selectedPatientId = shares[0].profile_id;
  }

  const timeline = await apiFetch(`/clinician/patients/${selectedPatientId}/timeline`);

  main.innerHTML = `
    <div class="alert alert-info">Clinician Portal Prototype — Displays only patient-authorised records within the active consent window. Not a certified EMR.</div>
    <div class="card">
      <div class="row" style="justify-content:space-between;">
        <div>
          <strong>Shared Patient:</strong>
          <select id="clin-patient-select" style="width:auto;margin:0 0.5rem;">
            ${shares.map((s) => `<option value="${s.profile_id}" ${s.profile_id === selectedPatientId ? "selected" : ""}>${escapeHtml(s.patient_name)} (${escapeHtml(s.purpose)})</option>`).join("")}
          </select>
        </div>
        <button class="btn btn-primary" id="btn-handover-pdf">Export Handover PDF</button>
      </div>
      <div class="muted" style="margin-top:0.5rem;">
        Blood Group: ${escapeHtml(timeline.patient.blood_group || "N/A")} |
        Allergies: ${escapeHtml((timeline.patient.allergies || []).join(", ") || "None")} |
        Consent Expires: ${escapeHtml(timeline.share.expires_at.slice(0, 16))}
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3>Shared Records (${timeline.records.length})</h3>
        ${timeline.records
          .map(
            (r) => `<div style="padding:0.7rem 0;border-bottom:1px solid var(--border);">
              <div class="row" style="justify-content:space-between;">
                <strong>${escapeHtml(r.title)}</strong>
                ${statusBadge(r.verification_status)}
              </div>
              <div class="muted">${escapeHtml(r.event_date)} • ${escapeHtml(r.record_type)} • Origin: ${escapeHtml(r.source_origin)}</div>
              <p style="margin:0.35rem 0;">${escapeHtml(r.summary_text)}</p>
              <div class="row">
                <button class="btn btn-sm btn-primary" data-clin-verify="${r.id}" data-vstat="clinician_verified">Verify Record</button>
                <button class="btn btn-sm btn-danger" data-clin-verify="${r.id}" data-vstat="conflicting">Flag Conflict</button>
              </div>
            </div>`
          )
          .join("")}
      </div>
      <div class="card">
        <h3>Clinician Notes & Follow-ups</h3>
        <form id="form-clin-note">
          <label>Clinical Note</label><textarea name="note_text" rows="3" required></textarea>
          <label>Follow-up Date (optional)</label><input name="follow_up_date" type="date" />
          <button class="btn btn-primary" type="submit">Save Clinician Note</button>
        </form>
        <hr style="border:none;border-top:1px solid var(--border);margin:0.85rem 0;" />
        ${
          timeline.clinician_notes.length
            ? timeline.clinician_notes
                .map(
                  (n) => `<div style="padding:0.45rem 0;border-bottom:1px solid var(--border);">
                    <div>${escapeHtml(n.note_text)}</div>
                    <div class="muted">${escapeHtml(n.created_at.slice(0, 10))} • Follow-up: ${escapeHtml(n.follow_up_date || "None")}</div>
                  </div>`
                )
                .join("")
            : `<p class="muted">No clinician notes yet.</p>`
        }
      </div>
    </div>
  `;

  document.getElementById("clin-patient-select")?.addEventListener("change", (e) => {
    selectedPatientId = e.target.value;
    hooks.render();
  });
  document.getElementById("btn-handover-pdf")?.addEventListener("click", async () => {
    const blob = await apiFetch(`/clinician/patients/${selectedPatientId}/handover`);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `jeevacare-handover-${selectedPatientId.slice(0, 8)}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  });
  document.querySelectorAll("[data-clin-verify]").forEach((b) => {
    b.addEventListener("click", async () => {
      await apiFetch(`/clinician/records/${b.dataset.clinVerify}/verify`, {
        method: "POST",
        body: JSON.stringify({ verification_status: b.dataset.vstat, reason: "Reviewed in Clinician Portal" }),
      });
      hooks.render();
    });
  });
  document.getElementById("form-clin-note")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    await apiFetch(`/clinician/patients/${selectedPatientId}/notes`, {
      method: "POST",
      body: JSON.stringify({
        note_text: fd.get("note_text"),
        follow_up_date: fd.get("follow_up_date") || null,
      }),
    });
    hooks.render();
  });
}
