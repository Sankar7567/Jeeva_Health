"""Build JeevaCare Innovision AP 2026 presentation from the official template."""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

TEMPLATE_PATH = Path("/home/sankar/health/presentation/template.pptx")
OUT_PPTX = Path("/home/sankar/health/JeevaCare_Innovision_AP_2026.pptx")

# Cohesive healthcare + template-compatible palette
TEAL_DARK = RGBColor(0x0F, 0x76, 0x6E)
TEAL_MID = RGBColor(0x14, 0xB8, 0xA6)
TEAL_SOFT = RGBColor(0xE6, 0xF4, 0xF1)
PURPLE_DARK = RGBColor(0x2E, 0x10, 0x65)
PURPLE_SOFT = RGBColor(0xED, 0xE9, 0xFE)
SLATE_900 = RGBColor(0x0F, 0x17, 0x2A)
SLATE_700 = RGBColor(0x33, 0x41, 0x55)
SLATE_500 = RGBColor(0x64, 0x74, 0x8B)
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AMBER_SOFT = RGBColor(0xFE, 0xF3, 0xC7)
AMBER_DARK = RGBColor(0xB4, 0x53, 0x09)
BLUE_SOFT = RGBColor(0xE0, 0xF2, 0xFE)
BLUE_DARK = RGBColor(0x03, 0x69, 0xA1)
GREEN_SOFT = RGBColor(0xDC, 0xFC, 0xE7)
GREEN_DARK = RGBColor(0x15, 0x80, 0x3D)

FONT_FAMILY = "Arial"


def add_box(slide, left, top, w, h, *, fill=WHITE, border=BORDER_GRAY, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(w), Inches(h))
    if rounded:
        try:
            sh.adjustments[0] = 0.06
        except Exception:
            pass
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if border is not None:
        sh.line.color.rgb = border
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh


def add_text(
    slide,
    left,
    top,
    w,
    h,
    text,
    *,
    size=16,
    bold=False,
    color=SLATE_900,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font_name=FONT_FAMILY,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, w, h, items, *, size=15, color=SLATE_700, space_after=6):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if lead:
            r1 = p.add_run()
            r1.text = f"• {lead}: "
            r1.font.name = FONT_FAMILY
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = SLATE_900
        r2 = p.add_run()
        r2.text = body if lead else f"• {body}"
        r2.font.name = FONT_FAMILY
        r2.font.size = Pt(size)
        r2.font.bold = False
        r2.font.color.rgb = color
    return tb


def add_card(slide, left, top, w, h, title, body_lines, *, header_bg=TEAL_DARK, card_bg=WHITE, border=BORDER_GRAY, title_size=15, body_size=13):
    add_box(slide, left, top, w, h, fill=card_bg, border=border, border_pt=1.0)
    add_box(slide, left, top, w, 0.44, fill=header_bg, border=None, rounded=False)
    add_text(slide, left + 0.12, top + 0.05, w - 0.24, 0.36, title, size=title_size, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    tb = slide.shapes.add_textbox(Inches(left + 0.12), Inches(top + 0.50), Inches(w - 0.24), Inches(h - 0.56))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, line in enumerate(body_lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.name = FONT_FAMILY
        r.font.size = Pt(body_size)
        r.font.color.rgb = SLATE_700


def add_arrow(slide, left, top, w, h, *, direction="right", color=TEAL_DARK):
    st = MSO_SHAPE.RIGHT_ARROW if direction == "right" else MSO_SHAPE.DOWN_ARROW
    sh = slide.shapes.add_shape(st, Inches(left), Inches(top), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return sh


def build_deck():
    prs = Presentation(str(TEMPLATE_PATH))
    slides = list(prs.slides)

    # ------------------------------------------------------------------
    # SLIDE 1 — PROJECT TITLE (Preserve 1M1B logo, Innovision AP 2026 & AI artwork)
    # ------------------------------------------------------------------
    s1 = slides[0]
    # Center "Innovision AP 2026" slightly higher and cleaner without altering its font
    title_shape = s1.shapes[7]
    title_shape.left = Inches(2.5)
    title_shape.top = Inches(2.75)
    title_shape.width = Inches(15.0)
    title_shape.height = Inches(0.95)
    for p in title_shape.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size = Pt(34)
            r.font.color.rgb = SLATE_700

    # Theme pill
    add_box(s1, 7.2, 3.85, 5.6, 0.48, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.2)
    add_text(s1, 7.2, 3.85, 5.6, 0.48, "Theme: Healthcare & Public Welfare", size=16, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Dominant JeevaCare Title
    add_text(s1, 4.2, 4.55, 11.6, 1.35, "JeevaCare", size=68, bold=True, color=PURPLE_DARK, align=PP_ALIGN.CENTER)
    add_text(
        s1,
        4.2,
        5.90,
        11.6,
        0.65,
        "Your Health History. Connected, Understandable, and Always Within Reach.",
        size=22,
        bold=True,
        color=TEAL_DARK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        s1,
        4.6,
        6.68,
        10.8,
        1.10,
        "A local-first, AI-assisted personal health companion that helps individuals and families organise, understand, verify, and consent-share their longitudinal health records.",
        size=18,
        color=SLATE_700,
        align=PP_ALIGN.CENTER,
    )
    add_box(s1, 6.8, 8.20, 6.4, 0.56, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(s1, 6.8, 8.20, 6.4, 0.56, "Team: [Insert Team Name]  |  Prototype Build v0.1", size=15, bold=True, color=PURPLE_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------
    # SLIDE 2 — TEAM DETAILS (Preserve purple border, 1M1B logo & 5x5 table)
    # ------------------------------------------------------------------
    s2 = slides[1]
    team_label = s2.shapes[3]
    team_label.width = Inches(14.0)
    team_label.text_frame.paragraphs[0].runs[0].text = "NAME OF THE TEAM:  [Insert Team Name]"

    table = s2.shapes[2].table
    placeholders = [
        ["[Member 1 Name — Lead]", "[Dept / Year]", "[member1@institution.edu]", "[+91-XXXXXXXXXX]", "[Institution Name]"],
        ["[Member 2 Name]", "[Dept / Year]", "[member2@institution.edu]", "[+91-XXXXXXXXXX]", "[Institution Name]"],
        ["[Member 3 Name]", "[Dept / Year]", "[member3@institution.edu]", "[+91-XXXXXXXXXX]", "[Institution Name]"],
        ["[Member 4 Name]", "[Dept / Year]", "[member4@institution.edu]", "[+91-XXXXXXXXXX]", "[Institution Name]"],
    ]
    for r_idx, row_vals in enumerate(placeholders, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.runs[0] if p.runs else p.add_run()
            r.text = val
            r.font.name = FONT_FAMILY
            r.font.size = Pt(14)
            r.font.color.rgb = SLATE_700

    # ------------------------------------------------------------------
    # SLIDE 3 — GLE CERTIFICATES (Preserve 4 frames, label clearly as pending)
    # ------------------------------------------------------------------
    s3 = slides[2]
    add_text(s3, 10.10, 0.90, 9.20, 0.44, "Pending: insert official IBM SkillsBuild / GLE certificate images below.", size=14, color=SLATE_500, align=PP_ALIGN.RIGHT)
    cert_boxes = [
        (2.96, 1.87, 5.94, 4.01, "Member 1 — GLE Certificate"),
        (9.72, 1.87, 5.94, 4.01, "Member 2 — GLE Certificate"),
        (2.96, 6.69, 5.94, 4.01, "Member 3 — GLE Certificate"),
        (9.72, 6.69, 5.94, 4.01, "Member 4 — GLE Certificate"),
    ]
    for bx, by, bw, bh, lbl in cert_boxes:
        add_box(s3, bx + 0.35, by + 1.25, bw - 0.70, 1.40, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.0)
        add_text(s3, bx + 0.45, by + 1.38, bw - 0.90, 0.50, lbl, size=18, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER)
        add_text(s3, bx + 0.45, by + 1.92, bw - 0.90, 0.55, "[Certificate Pending — Insert Screenshot / PDF Export]", size=14, color=SLATE_700, align=PP_ALIGN.CENTER)

    # ------------------------------------------------------------------
    # SLIDE 4 — PROBLEM STATEMENT (Preserve Theme Name / Problem Statement / Describe Problem)
    # ------------------------------------------------------------------
    s4 = slides[3]
    # Populate right next to existing headings in shape[0] without overlapping
    add_box(s4, 3.65, 0.80, 15.60, 0.62, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.2)
    add_text(s4, 3.80, 0.85, 15.30, 0.52, "Healthcare & Public Welfare  (Focus: Andhra Pradesh, India — Multilingual: English & Telugu)", size=19, bold=True, color=TEAL_DARK, valign=MSO_ANCHOR.MIDDLE)

    add_box(s4, 4.95, 2.08, 14.30, 0.82, fill=WHITE, border=PURPLE_DARK, border_pt=1.2)
    add_text(s4, 5.10, 2.12, 14.00, 0.74, "Fragmented Patient Health Records and Poor Continuity of Personal Health Information", size=20, bold=True, color=PURPLE_DARK, valign=MSO_ANCHOR.MIDDLE)

    # Describe Problem: Visual Narrative (Left: Fragmented Sources -> Center: Patient Impact -> Right: Positioning)
    add_card(
        s4,
        0.71,
        4.55,
        5.80,
        5.75,
        "1. Fragmented Health Encounters",
        [
            "• Patients visit multiple clinics, hospitals, and diagnostic labs over time.",
            "• Records arrive as paper prescriptions, PDFs, lab printouts, and discharge notes.",
            "• Different formats and facilities leave histories scattered and duplicated.",
            "• Dependent family members' records are easily misplaced or mixed up.",
        ],
        header_bg=PURPLE_DARK,
        body_size=15,
    )
    add_arrow(s4, 6.62, 7.15, 0.55, 0.45, direction="right", color=TEAL_DARK)
    add_card(
        s4,
        7.28,
        4.55,
        5.80,
        5.75,
        "2. Gaps in Continuity & Understanding",
        [
            "• Prior diagnoses, allergies, and lab trends are often unavailable at the next visit.",
            "• Patients struggle to interpret technical lab terms and dosage instructions.",
            "• Missed follow-ups and unverified changes reduce continuity of care.",
            "• Families lack a simple, offline-accessible personal health timeline.",
        ],
        header_bg=TEAL_DARK,
        body_size=15,
    )
    add_arrow(s4, 13.19, 7.15, 0.55, 0.45, direction="right", color=TEAL_DARK)
    add_card(
        s4,
        13.85,
        4.55,
        5.45,
        5.75,
        "3. Complementary Positioning",
        [
            "• Initiatives like ABDM, eSanjeevani, and AP's SANJEEVANI address delivery, telemedicine, and record exchange.",
            "• JeevaCare does NOT replace these systems and claims no official integration.",
            "• Focus: empowering the patient to organise, understand, verify, and share their personal history locally.",
        ],
        header_bg=SLATE_700,
        card_bg=TEAL_SOFT,
        body_size=15,
    )

    # ------------------------------------------------------------------
    # SLIDE 5 — PROPOSED SOLUTION (Overview + 9 Core Capabilities)
    # ------------------------------------------------------------------
    s5 = slides[4]
    add_box(s5, 4.75, 0.78, 14.55, 0.72, fill=TEAL_DARK, border=None)
    add_text(
        s5,
        4.92,
        0.82,
        14.20,
        0.64,
        "JeevaCare: A patient-first, local-first health companion turning scattered documents into an organised, verifiable timeline.",
        size=17.5,
        bold=True,
        color=WHITE,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Top 3x3 capability grid
    caps = [
        ("Personal & Family Profiles", ["Separate profiles for self, spouse, children, and parents.", "Blood group, allergies, conditions, and strict profile isolation."], TEAL_DARK),
        ("Medical Document Vault", ["Upload PDFs, images, or text; original files preserved locally.", "9 medical categories, SHA-256 duplicate & magic-byte checks."], TEAL_DARK),
        ("Local Extraction & Review", ["Local PDF/text parsing for dates, providers, labs, and meds.", "Human review required before confirming ai_extracted drafts."], PURPLE_DARK),
        ("Longitudinal Timeline", ["Chronological history with category, date, and search filters.", "Clear status badges: verified, confirmed, unverified, conflicting."], TEAL_DARK),
        ("AI Health Companion", ["Bounded <=1B local SLM; strict Record Q&A vs General Education.", "Cites source records & dates; 108/112 emergency guardrails."], PURPLE_DARK),
        ("Health Insights & Trends", ["Real numeric lab measurement charts over time (SVG).", "Medication history and incomplete-information indicators."], TEAL_DARK),
        ("Reminders & Follow-ups", ["Local medication, appointment, and vaccination reminders.", "Self-reported adherence; offline Android notifications."], SLATE_700),
        ("Consent Sharing & PDF", ["Export multi-page PDF summaries separating confirmed vs draft.", "Time-limited, record-scoped clinician consent with instant revoke."], SLATE_700),
        ("Clinician & Admin Portals", ["Clinician verification, notes, and handover PDF export.", "Admin user/role controls, audit logs, and AI on/off toggle."], SLATE_700),
    ]
    start_x, start_y = 0.71, 1.85
    cw, ch = 6.00, 2.52
    gx, gy = 0.28, 0.25
    for idx, (ctitle, clines, hdr) in enumerate(caps):
        row = idx // 3
        col = idx % 3
        add_card(s5, start_x + col * (cw + gx), start_y + row * (ch + gy), cw, ch, ctitle, clines, header_bg=hdr, title_size=15, body_size=13.5)

    # Bottom status banner
    add_box(s5, 0.71, 10.48, 18.56, 0.48, fill=GREEN_SOFT, border=GREEN_DARK, border_pt=1.0)
    add_text(s5, 0.85, 10.48, 18.28, 0.48, "Useful Without AI: Core workflows (auth, profiles, upload, timeline, reminders, PDF export, sharing, clinician & admin portals) operate even when AI is stopped.", size=14, bold=True, color=GREEN_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------
    # SLIDE 6 — ARCHITECTURE BLUEPRINT (Local-First 5-Layer Diagram)
    # ------------------------------------------------------------------
    s6 = slides[5]
    add_box(s6, 5.65, 0.78, 13.90, 0.62, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(s6, 5.80, 0.82, 13.60, 0.54, "100% Local-First Topology — Laptop-Hosted Backend + Android Over Local Wi-Fi (Zero Paid Cloud APIs)", size=15.5, bold=True, color=PURPLE_DARK, valign=MSO_ANCHOR.MIDDLE)

    # Left: Client Layer
    add_card(
        s6, 0.45, 1.75, 4.20, 4.30,
        "Client Layer",
        [
            "• Android App (Kotlin + Compose, API 26+)",
            "  - Local SQLite cache & WorkManager sync",
            "  - Offline upload queue & notifications",
            "• Web SPA (Patient, Clinician, Admin)",
            "  - English & Telugu Unicode UI",
            "  - Light & Dark accessible themes",
        ],
        header_bg=TEAL_DARK,
        body_size=13,
    )
    add_arrow(s6, 4.75, 3.65, 0.48, 0.40, direction="right", color=TEAL_DARK)

    # Center: Local Application Backend
    add_card(
        s6, 5.33, 1.75, 4.75, 4.30,
        "Local Backend (Starlette / Python)",
        [
            "• Auth & RBAC (scrypt + SHA-256 sessions)",
            "• Family Profile Isolation Middleware",
            "• Document Vault & Idempotent Upload",
            "• Timeline, Insights & Revision Audit",
            "• Reminders & Pure-Python PDF Export",
            "• Consent-Scoped Sharing & Revocation",
        ],
        header_bg=PURPLE_DARK,
        body_size=13,
    )
    add_arrow(s6, 10.18, 3.65, 0.48, 0.40, direction="right", color=PURPLE_DARK)

    # Right Top: Document Intelligence
    add_card(
        s6, 10.76, 1.75, 4.25, 4.30,
        "Document Intelligence",
        [
            "1. Magic-byte & MIME validation",
            "2. Local PDF/text extraction (pdftotext)",
            "3. Category classification (9 types)",
            "4. Lab & medication regex extraction",
            "5. SHA-256 duplicate & conflict checks",
            "6. Mandatory Human Review before confirm",
        ],
        header_bg=TEAL_DARK,
        body_size=13,
    )

    # Far Right: AI Layer
    add_card(
        s6, 15.25, 1.75, 4.30, 4.30,
        "Local AI Layer (Ollama)",
        [
            "• qwen2.5:0.5b (494M params <= 1B cap)",
            "• Profile-isolated RAG over records",
            "• Separated Record Q&A vs Education",
            "• Emergency (108/112) safety guardrails",
            "• AI availability check + 60s timeout",
            "• Deterministic fallback when AI off",
        ],
        header_bg=BLUE_DARK,
        body_size=13,
    )

    # Down arrows to Data Layer
    add_arrow(s6, 2.35, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)
    add_arrow(s6, 7.50, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)
    add_arrow(s6, 12.65, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)

    # Bottom: Data & Connectivity Layer
    add_card(
        s6, 0.45, 6.85, 9.63, 3.75,
        "Local Data & Storage Layer",
        [
            "• Local Relational Database (SQLite WAL mode with foreign keys; repository pattern ready for PostgreSQL)",
            "• Local Document Filesystem (/data/uploads/<profile_id>/<uuid>.<ext>) with SHA-256 integrity",
            "• Immutable Record Revisions (record_revisions) + Security Audit Logs (audit_logs, no raw secrets/PHI)",
            "• Android Local SQLite Cache + Persistent Pending Upload Queue (survives connection loss)",
        ],
        header_bg=SLATE_700,
        body_size=13.5,
    )
    add_card(
        s6, 10.32, 6.85, 9.23, 3.75,
        "Local Connectivity & Security Boundaries",
        [
            "• Laptop hosts Backend (port 8000), Web UI (port 5173), DB, Storage, and Ollama (port 11434)",
            "• Android smartphone connects over same local Wi-Fi (configurable server URL, never hardcoded)",
            "• Operates without internet connectivity during normal usage",
            "• Prototype Note: Uses local HTTP on trusted LAN; production deployment requires TLS/HTTPS",
        ],
        header_bg=TEAL_DARK,
        card_bg=TEAL_SOFT,
        body_size=13.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 7 — USER JOURNEY & PRODUCT DEMONSTRATION
    # ------------------------------------------------------------------
    s7 = slides[6]
    add_text(s7, 4.75, 0.90, 14.55, 0.46, "End-to-End Patient Journey (Working Local Prototype — Synthetic Demo Data)", size=18, bold=True, color=TEAL_DARK)

    steps = [
        ("1. Upload", "Upload Rx or lab report (Web or Android offline queue)"),
        ("2. Extract", "Local pipeline parses text, dates, labs & meds"),
        ("3. Verify", "Patient reviews & confirms ai_extracted draft"),
        ("4. Organise", "Added to chronological family-isolated timeline"),
        ("5. Understand", "AI explains records with source citations & dates"),
        ("6. Follow Up", "Schedule medication & visit reminders locally"),
        ("7. Share", "Grant time-limited consent; clinician verifies & exports"),
    ]
    sx = 0.55
    sw = 2.48
    for idx, (stitle, sbody) in enumerate(steps):
        add_card(s7, sx, 1.70, sw, 2.35, stitle, [sbody], header_bg=TEAL_DARK if idx % 2 == 0 else PURPLE_DARK, title_size=14, body_size=12.5)
        if idx < len(steps) - 1:
            add_arrow(s7, sx + sw + 0.04, 2.70, 0.22, 0.28, direction="right", color=SLATE_500)
        sx += sw + 0.30

    # Transformation + Conceptual UI Preview Cards
    add_card(
        s7, 0.55, 4.45, 5.95, 6.05,
        "Before: Scattered Records",
        [
            "• Paper prescription from local clinic",
            "• Lab PDF with unformatted HbA1c & Glucose values",
            "• Separate reports for self & elderly parent",
            "• Hard to recall baseline values during consultation",
            "",
            "Status without JeevaCare:",
            "  No unified timeline, no verification provenance, no reminders.",
        ],
        header_bg=AMBER_DARK,
        card_bg=AMBER_SOFT,
        body_size=14,
    )
    add_arrow(s7, 6.62, 7.20, 0.55, 0.45, direction="right", color=TEAL_DARK)
    add_card(
        s7, 7.28, 4.45, 6.10, 6.05,
        "After: Structured Timeline (Prototype)",
        [
            "Active Profile: Ramesh Rao (Demo)  |  O+  |  Allergy: Penicillin",
            "--------------------------------------------------",
            "[2026-11-18] Outpatient Rx — Metformin 500mg  [patient_confirmed]",
            "[2026-11-15] Follow-up HbA1c: 6.7%            [patient_confirmed]",
            "[2026-06-10] Baseline HbA1c: 7.4%             [clinician_verified]",
            "",
            "Insights: Real SVG trend (7.4% -> 6.7%) + active evening reminder.",
        ],
        header_bg=TEAL_DARK,
        body_size=13.5,
    )
    add_card(
        s7, 13.65, 4.45, 5.80, 6.05,
        "Grounded AI & Clinician Handover",
        [
            "AI Companion (qwen2.5:0.5b — Record Q&A):",
            "  \"Your documented HbA1c on 2026-11-15 is 6.7% [2], down from 7.4% on 2026-06-10 [1].\"",
            "  Sources cited with dates & verification status.",
            "",
            "Clinician Portal (Consent-Scoped):",
            "  Dr. Anitha Devi reviews ONLY selected records, verifies status, adds follow-up note & exports Handover PDF.",
        ],
        header_bg=PURPLE_DARK,
        card_bg=BLUE_SOFT,
        body_size=13.5,
    )

    # ------------------------------------------------------------------
    # SLIDE 8 — AI AND IBM ECOSYSTEM (Preserve all 3 required headings)
    # ------------------------------------------------------------------
    s8 = slides[7]
    # Heading 0: Role of AI in solution: (top=0.87)
    add_box(s8, 0.52, 1.58, 18.90, 3.35, fill=WHITE, border=TEAL_DARK, border_pt=1.0)
    add_bullets(
        s8,
        0.70,
        1.68,
        9.20,
        3.15,
        [
            ("Bounded Local Model", "Ollama qwen2.5:0.5b (494M params <= 1B cap, Apache 2.0, CPU-compatible)."),
            ("Document Intelligence", "Assists classification, structured lab/medication extraction & uncertainty flagging."),
            ("Grounded Companion", "Summarises history, explains medical terms (EN & TE), cites record dates & status."),
        ],
        size=14.5,
        space_after=8,
    )
    add_bullets(
        s8,
        10.10,
        1.60,
        9.15,
        3.25,
        [
            ("Safety Boundaries", "Never diagnoses, prescribes, alters doses, or replaces emergency care (108/112 notice)."),
            ("Deterministic Core", "Reminders, dates, calculations, RBAC, consent & conflict checks use deterministic code."),
            ("AI-Disabled Mode", "All core workflows continue if Ollama is stopped; status pill shows AI Online/Offline."),
        ],
        size=14.5,
        space_after=8,
    )

    # Heading 1: Which IBM Tool/Labs have you used? (top=5.27)
    add_box(s8, 0.52, 6.02, 18.90, 2.15, fill=WHITE, border=PURPLE_DARK, border_pt=1.0)
    add_bullets(
        s8,
        0.70,
        6.14,
        18.50,
        1.95,
        [
            ("IBM SkillsBuild (GLE)", "[Insert completed IBM SkillsBuild courses / lab badges — certificates pending on Slide 3]."),
            ("IBM Granite (Evaluated)", "Evaluated Granite 3.1 Dense 2B (Apache 2.0); not selected as primary LLM to respect the <= 1B parameter cap."),
            ("Zero Paid Cloud APIs", "Product does NOT depend on paid IBM watsonx cloud APIs; all inference runs locally."),
        ],
        size=14.5,
        space_after=8,
    )

    # Heading 2: Have you used IBM BOB for your project, if yes then how? (top=8.43)
    add_box(s8, 0.52, 9.26, 18.90, 1.50, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(
        s8,
        0.70,
        9.34,
        18.50,
        1.32,
        "[Confirm team usage: e.g., Used during development for architecture planning, debugging, test generation, and documentation — OR mark Not Used if inapplicable.]  Note: IBM Bob is a development assistant only; it is NOT the healthcare AI model running inside JeevaCare.",
        size=14.5,
        color=SLATE_900,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # ------------------------------------------------------------------
    # SLIDE 9 — PERSONAL STORY OR MOTIVATION (Preserve white background & question)
    # ------------------------------------------------------------------
    s9 = slides[8]
    add_box(s9, 1.21, 2.85, 17.58, 5.45, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.4)
    add_text(
        s9,
        1.65,
        3.20,
        16.70,
        1.35,
        "Across everyday healthcare encounters, we observed how patients and families—especially elders managing chronic conditions—carry scattered paper prescriptions, lab printouts, and discharge notes across multiple clinics.",
        size=21,
        color=SLATE_900,
    )
    add_bullets(
        s9,
        1.65,
        4.75,
        16.70,
        3.20,
        [
            ("Patient Understanding", "Medical reports are often filled with unfamiliar terms; patients deserve clear, source-backed explanations in English and Telugu."),
            ("Continuity of Care", "Bringing verified past measurements and medication history to every visit helps clinicians and reduces repeated guesswork."),
            ("Local-First & Patient-Controlled", "Health records should remain accessible offline and be shared only with explicit, revocable patient consent."),
        ],
        size=18,
        space_after=12,
    )
    add_box(s9, 2.60, 8.85, 14.80, 1.10, fill=PURPLE_DARK, border=None)
    add_text(
        s9,
        2.80,
        8.85,
        14.40,
        1.10,
        "JeevaCare puts every patient's health history back in their own hands—connected, understandable, and always within reach.",
        size=20,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
