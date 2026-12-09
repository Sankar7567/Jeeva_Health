import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { t } from "../public/js/i18n.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(__dirname, "..", "public");

test("Telugu i18n renders Unicode and flags missing keys explicitly", () => {
  assert.equal(t("en", "app_title"), "JeevaCare");
  assert.match(t("te", "app_title"), /జీవకేర్/);
  assert.equal(t("te", "non_existent_key"), "[TE-missing: non_existent_key]");
});

test("All web frontend static assets exist", () => {
  for (const rel of [
    "index.html",
    "css/styles.css",
    "js/api.js",
    "js/i18n.js",
    "js/app.js",
    "js/patient.js",
    "js/clinician.js",
    "js/admin.js",
  ]) {
    const full = path.join(PUBLIC_DIR, rel);
    assert.ok(fs.existsSync(full), `Missing asset: ${rel}`);
  }
});
