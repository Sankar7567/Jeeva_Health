import { apiFetch, getApiBase, getToken } from "./api.js";
import { t } from "./i18n.js";
import { escapeHtml, statusBadge } from "./app.js";

function renderProfileBanner(state, onSwitch) {
  if (!state.profiles.length) return "";
  const active = state.profiles.find((p) => p.id === state.activeProfileId) || state.profiles[0];
  return `
    <div class="profile-banner">
      <div>
        <strong>${t(state.lang, "active_profile")}:</strong>
        <span>${escapeHtml(active.full_name)}</span>
        <span class="badge badge-neutral">${escapeHtml(active.relationship_type)}</span>
        ${active.blood_group ? `<span class="badge badge-info">${escapeHtml(active.blood_group)}</span>` : ""}
        ${active.is_demo_data ? `<span class="badge badge-warn">Demo Data</span>` : ""}
      </div>
      <div class="row">
        <select id="profile-switcher" style="margin:0;width:auto;">
          ${state.profiles
            .map(
              (p) =>
                `<option value="${p.id}" ${p.id === active.id ? "selected" : ""}>${escapeHtml(p.full_name)} (${escapeHtml(p.relationship_type)})</option>`
            )
            .join("")}
        </select>
      </div>
    </div>
  `;
}

function bindProfileSwitcher(state, hooks) {
  document.getElementById("profile-switcher")?.addEventListener("change", (e) => {
    state.activeProfileId = e.target.value;
    localStorage.setItem("jc_profile_id", state.activeProfileId);
    hooks.render();
  });
}

function renderLabSvgChart(testName, points) {
  const numeric = points.filter((p) => typeof p.value_numeric === "number");
  if (numeric.length < 2) {
    return `<p class="muted">Need at least 2 numeric measurements for ${escapeHtml(testName)} to plot a chart (currently ${numeric.length}).</p>`;
  }
  const w = 460;
  const h = 140;
  const pad = 28;
  const vals = numeric.map((p) => p.value_numeric);
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = maxV - minV || 1;
  const coords = numeric.map((p, idx) => {
    const x = pad + (idx / (numeric.length - 1)) * (w - pad * 2);
    const y = h - pad - ((p.value_numeric - minV) / span) * (h - pad * 2);
    return { x, y, p };
  });
  const poly = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%;max-width:480px;height:auto;background:var(--surface-alt);border-radius:8px;">
      <polyline fill="none" stroke="var(--primary)" stroke-width="2.5" points="${poly}" />
      ${coords
        .map(
          (c) => `
          <circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="4" fill="var(--primary)" />
          <text x="${c.x.toFixed(1)}" y="${(c.y - 8).toFixed(1)}" font-size="10" text-anchor="middle" fill="var(--text)">${c.p.value_numeric}</text>
          <text x="${c.x.toFixed(1)}" y="${h - 8}" font-size="9" text-anchor="middle" fill="var(--text-muted)">${escapeHtml(c.p.measured_at)}</text>
        `
        )
        .join("")}
    </svg>
  `;
}

export async function renderPatientPortal(main, state, hooks) {
  if (state.authNotice) {
    // keep visible until dismissed
  }

  if (!state.profiles.length && state.tab !== "profiles") {
    main.innerHTML = `
      <div class="card">
        <h2>Welcome to JeevaCare</h2>
        <p class="muted">Create your first patient profile to start organising health records, reminders, and documents.</p>
        <button class="btn btn-primary" id="btn-go-create-profile">Create Patient Profile</button>
      </div>
    `;
    document.getElementById("btn-go-create-profile")?.addEventListener("click", () => {
      state.tab = "profiles";
      hooks.render();
    });
    return;
  }

  const active = state.profiles.find((p) => p.id === state.activeProfileId) || state.profiles[0];
  const banner = renderProfileBanner(state);

  if (state.tab === "overview") {
    const [records, reminders, insights] = await Promise.all([
      apiFetch(`/profiles/${active.id}/records`),
      apiFetch(`/profiles/${active.id}/reminders`),
      apiFetch(`/profiles/${active.id}/insights`),
    ]);
    const unverified = records.filter((r) => ["ai_extracted", "unverified", "conflicting"].includes(r.verification_status));
    main.innerHTML = `
      ${banner}
      ${state.authNotice ? `<div class="alert alert-info">${escapeHtml(state.authNotice)}</div>` : ""}
      <div class="grid-3">
        <div class="card"><h3>Total Records</h3><div style="font-size:1.6rem;font-weight:700;">${records.length}</div><div class="muted">${unverified.length} awaiting review</div></div>
        <div class="card"><h3>Active Reminders</h3><div style="font-size:1.6rem;font-weight:700;">${reminders.filter((r) => r.status === "active").length}</div><div class="muted">Self-reported tracking</div></div>
        <div class="card"><h3>Allergies & Conditions</h3><div class="muted">${escapeHtml((active.allergies || []).join(", ") || "None documented")}</div><div class="muted">${escapeHtml((active.conditions || []).join(", ") || "No conditions documented")}</div></div>
      </div>
      ${
        insights.missing_or_incomplete_indicators.length
          ? `<div class="alert alert-warn"><strong>Attention:</strong> ${insights.missing_or_incomplete_indicators.map(escapeHtml).join(" • ")}</div>`
          : ""
      }
      <div class="card">
        <h3>Recent Health Activity</h3>
        ${
          records.slice(0, 5).length
            ? records
                .slice(0, 5)
                .map(
                  (r) => `<div style="padding:0.5rem 0;border-bottom:1px solid var(--border);">
                    <div class="row" style="justify-content:space-between;">
                      <strong>${escapeHtml(r.title)}</strong>
                      ${statusBadge(r.verification_status)}
                    </div>
                    <div class="muted">${escapeHtml(r.event_date)} • ${escapeHtml(r.record_type)}</div>
                  </div>`
                )
                .join("")
            : `<p class="muted">${t(state.lang, "empty_records")}</p>`
        }
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    return;
  }

  if (state.tab === "profiles") {
    main.innerHTML = `
      ${banner}
      <div class="grid-2">
        <div class="card">
          <h3>Family Profiles</h3>
          ${state.profiles
            .map(
              (p) => `<div style="padding:0.6rem 0;border-bottom:1px solid var(--border);" class="row" >
                <div style="flex:1">
                  <strong>${escapeHtml(p.full_name)}</strong> (${escapeHtml(p.relationship_type)})
                  <div class="muted">DOB: ${escapeHtml(p.date_of_birth || "N/A")} | Blood: ${escapeHtml(p.blood_group || "N/A")}</div>
                </div>
                <button class="btn btn-sm" data-select-profile="${p.id}">Switch</button>
              </div>`
            )
            .join("")}
        </div>
        <div class="card">
          <h3>Add Family / Patient Profile</h3>
          <form id="form-new-profile">
            <label>Full Name</label><input name="full_name" required />
            <label>Relationship</label>
            <select name="relationship_type">
              <option value="self">Self</option><option value="spouse">Spouse</option>
              <option value="child">Child</option><option value="parent">Parent</option><option value="other">Other</option>
            </select>
            <label>Date of Birth</label><input name="date_of_birth" type="date" />
            <label>Blood Group</label><input name="blood_group" placeholder="e.g. O+" />
            <label>Allergies (comma-separated)</label><input name="allergies" placeholder="e.g. Penicillin" />
            <label>Existing Conditions (comma-separated)</label><input name="conditions" placeholder="e.g. Diabetes" />
            <button class="btn btn-primary" type="submit">Create Profile</button>
          </form>
        </div>
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.querySelectorAll("[data-select-profile]").forEach((b) => {
      b.addEventListener("click", () => {
        state.activeProfileId = b.dataset.selectProfile;
        localStorage.setItem("jc_profile_id", state.activeProfileId);
        state.tab = "overview";
        hooks.render();
      });
    });
    document.getElementById("form-new-profile")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const splitList = (v) => String(v || "").split(",").map((s) => s.trim()).filter(Boolean);
      const created = await apiFetch("/profiles", {
        method: "POST",
        body: JSON.stringify({
          full_name: fd.get("full_name"),
          relationship_type: fd.get("relationship_type"),
          date_of_birth: fd.get("date_of_birth") || null,
          blood_group: fd.get("blood_group") || null,
          allergies: splitList(fd.get("allergies")),
          conditions: splitList(fd.get("conditions")),
        }),
      });
      state.activeProfileId = created.id;
      localStorage.setItem("jc_profile_id", created.id);
      await hooks.reload();
    });
    return;
  }

  if (state.tab === "documents") {
    const docs = await apiFetch(`/profiles/${active.id}/documents`);
    main.innerHTML = `
      ${banner}
      <div class="card">
        <h3>Upload Medical Document (PDF, PNG, JPEG, TXT)</h3>
        <form id="form-upload-doc" class="grid-2">
          <div>
            <label>Select File</label>
            <input name="file" type="file" accept=".pdf,.png,.jpg,.jpeg,.txt" required />
            <label>Category</label>
            <select name="category">
              <option value="other">Auto-detect</option>
              <option value="prescription">Prescription</option>
              <option value="lab_report">Laboratory Report</option>
              <option value="discharge_summary">Discharge Summary</option>
              <option value="consultation_note">Consultation Note</option>
              <option value="imaging_report">Imaging Report</option>
              <option value="vaccination_record">Vaccination Record</option>
              <option value="referral_letter">Referral Letter</option>
              <option value="medical_certificate">Medical Certificate</option>
            </select>
          </div>
          <div>
            <label>Document Date (optional)</label><input name="document_date" type="date" />
            <label>Provider / Facility (optional)</label><input name="provider_name" placeholder="e.g. Guntur General Hospital" />
            <button class="btn btn-primary" type="submit">Upload & Process Locally</button>
          </div>
        </form>
        <div id="upload-status" class="muted"></div>
      </div>
      <div class="card">
        <h3>Stored Documents (${docs.length})</h3>
        ${
          docs.length
            ? docs
                .map(
                  (d) => `<div style="padding:0.7rem 0;border-bottom:1px solid var(--border);">
                    <div class="row" style="justify-content:space-between;">
                      <div>
                        <strong>${escapeHtml(d.original_filename)}</strong>
                        <span class="badge badge-neutral">${escapeHtml(d.category)}</span>
                        <span class="badge ${d.ocr_status === "completed" ? "badge-ok" : "badge-warn"}">OCR: ${escapeHtml(d.ocr_status)}</span>
                        ${d.duplicate_of_document_id ? `<span class="badge badge-danger">Duplicate File</span>` : ""}
                      </div>
                      <div class="row">
                        <button class="btn btn-sm" data-dl-doc="${d.id}" data-fname="${escapeHtml(d.original_filename)}">Download</button>
                        <button class="btn btn-sm btn-danger" data-del-doc="${d.id}">Delete</button>
                      </div>
                    </div>
                    <div class="muted">Date: ${escapeHtml(d.document_date || "Undated")} | Provider: ${escapeHtml(d.provider_name || "Unknown")} | Confidence: ${d.extraction_confidence ?? 0}</div>
                    ${d.extraction?.notes ? `<div class="muted" style="font-size:0.82rem;">${escapeHtml(d.extraction.notes)}</div>` : ""}
                  </div>`
                )
                .join("")
            : `<p class="muted">No documents uploaded yet.</p>`
        }
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.getElementById("form-upload-doc")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const statusEl = document.getElementById("upload-status");
      statusEl.textContent = "Uploading and processing locally...";
      try {
        const fd = new FormData(e.target);
        fd.append("auto_process", "true");
        await apiFetch(`/profiles/${active.id}/documents`, { method: "POST", body: fd });
        hooks.render();
      } catch (err) {
        statusEl.textContent = `Error: ${err.message}`;
      }
    });
    document.querySelectorAll("[data-del-doc]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/documents/${b.dataset.delDoc}`, { method: "DELETE" });
        hooks.render();
      });
    });
    document.querySelectorAll("[data-dl-doc]").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await fetch(`${getApiBase()}/documents/${b.dataset.dlDoc}/file`, {
          headers: { Authorization: `Bearer ${getToken()}` },
        });
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = b.dataset.fname;
        a.click();
        URL.revokeObjectURL(url);
      });
    });
    return;
  }

  if (state.tab === "timeline") {
    const records = await apiFetch(`/profiles/${active.id}/records`);
    main.innerHTML = `
      ${banner}
      <div class="card">
        <h3>Add Manual Health Record</h3>
        <form id="form-new-rec" class="grid-2">
          <div>
            <label>Record Type</label>
            <select name="record_type">
              <option value="consultation">Consultation</option><option value="prescription">Prescription</option>
              <option value="lab_test">Lab Test</option><option value="diagnosis">Diagnosis</option>
              <option value="vaccination">Vaccination</option><option value="observation">Patient Observation</option>
            </select>
            <label>Title</label><input name="title" required placeholder="e.g. OPD Visit — Fever" />
          </div>
          <div>
            <label>Event Date</label><input name="event_date" type="date" required />
            <label>Provider / Facility</label><input name="provider_name" placeholder="Optional" />
          </div>
          <div style="grid-column:1/-1;">
            <label>Summary / Notes</label><textarea name="summary_text" rows="2"></textarea>
            <button class="btn btn-primary" type="submit">Save Patient-Entered Record</button>
          </div>
        </form>
      </div>
      <div class="card">
        <h3>Longitudinal Health Timeline (${records.length})</h3>
        ${
          records.length
            ? records
                .map(
                  (r) => `<div style="padding:0.75rem 0;border-bottom:1px solid var(--border);">
                    <div class="row" style="justify-content:space-between;">
                      <div>
                        <strong>${escapeHtml(r.title)}</strong>
                        ${statusBadge(r.verification_status)}
                        <span class="badge badge-neutral">${escapeHtml(r.record_type)}</span>
                      </div>
                      <div class="row">
                        ${
                          ["ai_extracted", "unverified", "conflicting"].includes(r.verification_status)
                            ? `<button class="btn btn-sm btn-primary" data-confirm-rec="${r.id}">${t(state.lang, "confirm_record")}</button>`
                            : ""
                        }
                      </div>
                    </div>
                    <div class="muted">${escapeHtml(r.event_date)} | Provider: ${escapeHtml(r.provider_name || "N/A")} | Origin: ${escapeHtml(r.source_origin)}</div>
                    <p style="margin:0.35rem 0 0;">${escapeHtml(r.summary_text)}</p>
                    ${r.conflict_notes ? `<div class="alert alert-danger" style="margin-top:0.4rem;">Conflict: ${escapeHtml(r.conflict_notes)}</div>` : ""}
                  </div>`
                )
                .join("")
            : `<p class="muted">${t(state.lang, "empty_records")}</p>`
        }
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.getElementById("form-new-rec")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      await apiFetch(`/profiles/${active.id}/records`, {
        method: "POST",
        body: JSON.stringify({
          record_type: fd.get("record_type"),
          title: fd.get("title"),
          event_date: fd.get("event_date"),
          provider_name: fd.get("provider_name") || null,
          summary_text: fd.get("summary_text") || "",
        }),
      });
      hooks.render();
    });
    document.querySelectorAll("[data-confirm-rec]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/records/${b.dataset.confirmRec}/confirm`, { method: "POST" });
        hooks.render();
      });
    });
    return;
  }

  if (state.tab === "insights") {
    const insights = await apiFetch(`/profiles/${active.id}/insights`);
    const seriesEntries = Object.entries(insights.lab_series || {});
    main.innerHTML = `
      ${banner}
      <div class="alert alert-info">${escapeHtml(insights.note)}</div>
      <div class="card">
        <h3>Laboratory Measurement Series</h3>
        ${
          seriesEntries.length
            ? seriesEntries
                .map(
                  ([name, pts]) => `<div style="margin-bottom:1.25rem;">
                    <strong>${escapeHtml(name)}</strong>
                    ${renderLabSvgChart(name, pts)}
                    <div class="muted">${pts.map((p) => `${p.measured_at}: ${p.value_text} ${p.unit || ""}`).join(" • ")}</div>
                  </div>`
                )
                .join("")
            : `<p class="muted">No numeric lab measurements recorded yet.</p>`
        }
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>Medication History</h3>
          ${
            insights.medication_history.length
              ? insights.medication_history.map((m) => `<p><strong>${escapeHtml(m.title)}</strong> (${escapeHtml(m.event_date)})<br/><span class="muted">${escapeHtml(m.summary_text)}</span></p>`).join("")
              : `<p class="muted">No prescriptions recorded.</p>`
          }
        </div>
        <div class="card">
          <h3>Incomplete / Missing Information</h3>
          ${
            insights.missing_or_incomplete_indicators.length
              ? `<ul>${insights.missing_or_incomplete_indicators.map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>`
              : `<p class="muted">Profile basics are complete.</p>`
          }
        </div>
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    return;
  }

  if (state.tab === "companion") {
    const history = await apiFetch(`/profiles/${active.id}/ai/history`);
    main.innerHTML = `
      ${banner}
      <div class="card">
        <div class="row" style="justify-content:space-between;">
          <h3>AI Health Companion (Profile-Isolated)</h3>
          <button class="btn btn-sm" id="btn-clear-ai">Clear History</button>
        </div>
        <p class="muted">Record-Based Q&A cites your documented records and dates. General Education explains concepts without claiming personal medical facts. Never used for diagnosis or prescribing.</p>
        <div style="max-height:360px;overflow-y:auto;border:1px solid var(--border);border-radius:8px;padding:0.75rem;margin-bottom:0.85rem;">
          ${
            history.length
              ? history
                  .map(
                    (h) => `<div style="margin-bottom:0.85rem;padding-bottom:0.65rem;border-bottom:1px solid var(--border);">
                      <div><span class="badge badge-neutral">${escapeHtml(h.mode)}</span> <strong>You:</strong> ${escapeHtml(h.user_message)}</div>
                      <div style="margin-top:0.35rem;white-space:pre-wrap;">${escapeHtml(h.assistant_response)}</div>
                      <div class="muted" style="font-size:0.78rem;">AI Available: ${h.ai_available ? `Yes (${escapeHtml(h.ai_model_used)})` : "No (Deterministic Fallback)"} • Cited Records: ${h.cited_record_ids.length}</div>
                    </div>`
                  )
                  .join("")
              : `<p class="muted">Ask a question about ${escapeHtml(active.full_name)}'s records or general health concepts below.</p>`
          }
        </div>
        <form id="form-ai-ask">
          <div class="row" style="margin-bottom:0.5rem;">
            <select name="mode" style="width:auto;margin:0;">
              <option value="record_qa">Record-Based Q&A (Grounded in Records)</option>
              <option value="general_education">General Health Education</option>
            </select>
          </div>
          <textarea name="question" rows="2" required placeholder="e.g. Summarise my recent HbA1c results or explain what HbA1c means..."></textarea>
          <button class="btn btn-primary" type="submit">Ask Companion</button>
        </form>
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.getElementById("btn-clear-ai")?.addEventListener("click", async () => {
      await apiFetch(`/profiles/${active.id}/ai/history`, { method: "DELETE" });
      hooks.render();
    });
    document.getElementById("form-ai-ask")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      await apiFetch(`/profiles/${active.id}/ai/ask`, {
        method: "POST",
        body: JSON.stringify({ question: fd.get("question"), mode: fd.get("mode"), language: state.lang }),
      });
      hooks.render();
    });
    return;
  }

  if (state.tab === "reminders") {
    const reminders = await apiFetch(`/profiles/${active.id}/reminders`);
    main.innerHTML = `
      ${banner}
      <div class="alert alert-info">Browser reminders notify while JeevaCare is open. For background mobile alerts without internet, use the JeevaCare Android app. Adherence logs are self-reported.</div>
      <div class="grid-2">
        <div class="card">
          <h3>Create Reminder</h3>
          <form id="form-new-rem">
            <label>Type</label>
            <select name="reminder_type">
              <option value="medication">Medication</option><option value="appointment">Appointment</option>
              <option value="follow_up">Follow-up</option><option value="investigation">Investigation</option>
              <option value="vaccination">Vaccination</option><option value="lifestyle">Lifestyle</option>
            </select>
            <label>Title</label><input name="title" required placeholder="e.g. Metformin 500mg" />
            <label>Instructions</label><input name="instructions" placeholder="After dinner" />
            <label>Schedule Date & Time</label><input name="schedule_time" type="datetime-local" required />
            <label>Repeat</label>
            <select name="repeat_rule"><option value="once">Once</option><option value="daily">Daily</option><option value="weekly">Weekly</option></select>
            <button class="btn btn-primary" type="submit">Add Reminder</button>
          </form>
        </div>
        <div class="card">
          <h3>Reminders (${reminders.length})</h3>
          ${
            reminders.length
              ? reminders
                  .map(
                    (r) => `<div style="padding:0.6rem 0;border-bottom:1px solid var(--border);">
                      <div class="row" style="justify-content:space-between;">
                        <strong>${escapeHtml(r.title)}</strong>
                        <span class="badge badge-neutral">${escapeHtml(r.status)}</span>
                      </div>
                      <div class="muted">${escapeHtml(r.reminder_type)} • ${escapeHtml(r.schedule_time.slice(0, 16))} • ${escapeHtml(r.repeat_rule)}</div>
                      <div class="row" style="margin-top:0.4rem;">
                        <button class="btn btn-sm btn-primary" data-rem-log="${r.id}" data-act="completed">Mark Taken/Done</button>
                        <button class="btn btn-sm" data-rem-log="${r.id}" data-act="skipped">Skip</button>
                        <button class="btn btn-sm btn-danger" data-rem-del="${r.id}">Delete</button>
                      </div>
                    </div>`
                  )
                  .join("")
              : `<p class="muted">No reminders scheduled.</p>`
          }
        </div>
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.getElementById("form-new-rem")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      await apiFetch(`/profiles/${active.id}/reminders`, {
        method: "POST",
        body: JSON.stringify({
          reminder_type: fd.get("reminder_type"),
          title: fd.get("title"),
          instructions: fd.get("instructions") || null,
          schedule_time: new Date(fd.get("schedule_time")).toISOString(),
          repeat_rule: fd.get("repeat_rule"),
        }),
      });
      hooks.render();
    });
    document.querySelectorAll("[data-rem-log]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/reminders/${b.dataset.remLog}/log`, {
          method: "POST",
          body: JSON.stringify({ action: b.dataset.act }),
        });
        hooks.render();
      });
    });
    document.querySelectorAll("[data-rem-del]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/reminders/${b.dataset.remDel}`, { method: "DELETE" });
        hooks.render();
      });
    });
    return;
  }

  if (state.tab === "sharing") {
    const [records, clinicians, shares] = await Promise.all([
      apiFetch(`/profiles/${active.id}/records`),
      apiFetch("/clinicians"),
      apiFetch(`/profiles/${active.id}/shares`),
    ]);
    main.innerHTML = `
      ${banner}
      <div class="grid-2">
        <div class="card">
          <h3>Export & Local-Network Sharing</h3>
          <div class="row" style="margin-bottom:1rem;">
            <button class="btn btn-primary" id="btn-export-pdf">${t(state.lang, "export_pdf")}</button>
            <button class="btn" id="btn-export-backup">Export JSON Backup</button>
          </div>
          <label>Restore From Backup JSON</label>
          <input type="file" id="input-restore-backup" accept=".json" />
          <hr style="border:none;border-top:1px solid var(--border);margin:0.75rem 0;" />
          <h4>Share Selected Records with Clinician</h4>
          <form id="form-create-share">
            <label>Clinician</label>
            <select name="clinician_user_id" required>
              ${clinicians.map((c) => `<option value="${c.id}">${escapeHtml(c.full_name)} (${escapeHtml(c.facility_name || "Local")})</option>`).join("")}
            </select>
            <label>Purpose</label><input name="purpose" value="Clinical consultation" required />
            <label>Expires in (hours)</label><input name="expires_in_hours" type="number" value="48" min="1" max="720" />
            <label>Select Records to Share</label>
            <div style="max-height:180px;overflow-y:auto;border:1px solid var(--border);border-radius:8px;padding:0.5rem;margin-bottom:0.75rem;">
              ${records
                .map(
                  (r) => `<label style="display:flex;align-items:center;gap:0.4rem;font-weight:400;">
                    <input type="checkbox" name="record_ids" value="${r.id}" style="width:auto;margin:0;" checked />
                    <span>[${escapeHtml(r.event_date)}] ${escapeHtml(r.title)}</span>
                  </label>`
                )
                .join("") || `<span class="muted">No records available to share.</span>`}
            </div>
            <button class="btn btn-primary" type="submit" ${records.length ? "" : "disabled"}>Grant Time-Limited Consent</button>
          </form>
        </div>
        <div class="card">
          <h3>Sharing History & Revocation</h3>
          ${
            shares.length
              ? shares
                  .map(
                    (s) => `<div style="padding:0.6rem 0;border-bottom:1px solid var(--border);">
                      <div class="row" style="justify-content:space-between;">
                        <strong>${escapeHtml(s.clinician_name)}</strong>
                        ${
                          s.revoked_at
                            ? `<span class="badge badge-danger">Revoked</span>`
                            : `<button class="btn btn-sm btn-danger" data-revoke-share="${s.id}">Revoke Access</button>`
                        }
                      </div>
                      <div class="muted">${escapeHtml(s.purpose)} • ${s.allowed_record_ids.length} record(s) • Expires: ${escapeHtml(s.expires_at.slice(0, 16))}</div>
                    </div>`
                  )
                  .join("")
              : `<p class="muted">No active or past shares.</p>`
          }
        </div>
      </div>
    `;
    bindProfileSwitcher(state, hooks);
    document.getElementById("btn-export-pdf")?.addEventListener("click", async () => {
      const blob = await apiFetch(`/profiles/${active.id}/export/pdf`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `jeevacare-summary-${active.id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    });
    document.getElementById("btn-export-backup")?.addEventListener("click", async () => {
      const data = await apiFetch("/backup/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `jeevacare-backup-${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    });
    document.getElementById("input-restore-backup")?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const text = await file.text();
      await apiFetch("/backup/restore", { method: "POST", body: text });
      await hooks.reload();
    });
    document.getElementById("form-create-share")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const ids = fd.getAll("record_ids");
      if (!ids.length) return alert("Select at least one record.");
      await apiFetch(`/profiles/${active.id}/shares`, {
        method: "POST",
        body: JSON.stringify({
          clinician_user_id: fd.get("clinician_user_id"),
          purpose: fd.get("purpose"),
          expires_in_hours: Number(fd.get("expires_in_hours")),
          allowed_record_ids: ids,
        }),
      });
      hooks.render();
    });
    document.querySelectorAll("[data-revoke-share]").forEach((b) => {
      b.addEventListener("click", async () => {
        await apiFetch(`/shares/${b.dataset.revokeShare}/revoke`, { method: "POST" });
        hooks.render();
      });
    });
  }
}
