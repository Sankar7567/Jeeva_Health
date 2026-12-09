"""Build JeevaCare Innovision AP 2026 presentation from the official template."""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

TEMPLATE_PATH = Path("/home/sankar/health/presentation/template.pptx")
IBM_LOGO_PATH = Path("/home/sankar/health/presentation/ibm_logo.png")
SANKAR_CERT_PATH = Path("/home/sankar/health/presentation/certs/cert_sankar.png")
MEERA_CERT_PATH = Path("/home/sankar/health/presentation/certs/cert_meera.png")
OUT_PPTX = Path("/home/sankar/health/JeevaCare_Innovision_AP_2026.pptx")

# Cohesive healthcare + template-compatible palette
TEAL_DARK = RGBColor(0x0F, 0x76, 0x6E)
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


def remove_shape(shape):
    el = shape._element
    el.getparent().remove(el)


def build_deck():
    prs = Presentation(str(TEMPLATE_PATH))
    slides = list(prs.slides)

    # ------------------------------------------------------------------
    # SLIDE 1 — PROJECT TITLE (1M1B logo + IBM logo + Innovision AP 2026 + AI artwork)
    # ------------------------------------------------------------------
    s1 = slides[0]
    if IBM_LOGO_PATH.exists():
        s1.shapes.add_picture(str(IBM_LOGO_PATH), Inches(0.85), Inches(0.75), width=Inches(1.85))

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

    add_box(s1, 7.2, 3.85, 5.6, 0.48, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.2)
    add_text(s1, 7.2, 3.85, 5.6, 0.48, "Theme: Healthcare & Public Welfare", size=16, bold=True, color=TEAL_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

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
    add_box(s1, 6.6, 8.20, 6.8, 0.56, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(s1, 6.6, 8.20, 6.8, 0.56, "Team: biosynapse  |  Prototype Build v0.1", size=16, bold=True, color=PURPLE_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------
    # SLIDE 2 — TEAM DETAILS (biosynapse — 2 Members)
    # ------------------------------------------------------------------
    s2 = slides[1]
    team_label = s2.shapes[3]
    team_label.width = Inches(14.0)
    team_label.text_frame.paragraphs[0].runs[0].text = "NAME OF THE TEAM:  biosynapse"

    table = s2.shapes[2].table
    members = [
        ["K K S B Sankar (Lead)", "CSE 3rd Year", "shankar.kuchibhotla@gmail.com", "7993994471", "Srinivasa Institute of Engineering and Technology"],
        ["S Meera Yashmin", "CSE 3rd Year", "246n1a05m8@sriniet.edu.in", "8919085224", "Srinivasa Institute of Engineering and Technology"],
    ]
    for r_idx, row_vals in enumerate(members, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.runs[0] if p.runs else p.add_run()
            r.text = val
            r.font.name = FONT_FAMILY
            r.font.size = Pt(13.5)
            r.font.color.rgb = SLATE_900

    # Remove the 2 redundant empty rows for a clean 2-member table
    for r_idx in (4, 3):
        table._tbl.remove(table.rows[r_idx]._tr)

    # ------------------------------------------------------------------
    # SLIDE 3 — GLE CERTIFICATES (2-Member Team: Both SkillsBuild Certificates)
    # ------------------------------------------------------------------
    s3 = slides[2]
    # Remove unused 3rd and 4th template boxes for a clean 2-member layout
    remove_shape(s3.shapes[4])
    remove_shape(s3.shapes[3])

    # Reposition remaining 2 certificate frames side-by-side cleanly
    box1 = s3.shapes[1]
    box1.left, box1.top, box1.width, box1.height = Inches(1.10), Inches(2.25), Inches(8.40), Inches(6.60)
    box2 = s3.shapes[2]
    box2.left, box2.top, box2.width, box2.height = Inches(10.50), Inches(2.25), Inches(8.40), Inches(6.60)

    add_text(s3, 10.10, 0.90, 9.20, 0.44, "2-Member Team (biosynapse) — IBM SkillsBuild / GLE Certificates", size=14, color=SLATE_500, align=PP_ALIGN.RIGHT)

    # Frame 1: K K S B Sankar (Actual uploaded certificate)
    add_text(s3, 1.30, 2.50, 8.00, 0.50, "Member 1: K K S B Sankar (Lead — IBM SkillsBuild)", size=18, bold=True, color=PURPLE_DARK, align=PP_ALIGN.CENTER)
    if SANKAR_CERT_PATH.exists():
        # Image is 1530x455 (ratio ~3.36). Width 7.90 -> Height ~2.35
        s3.shapes.add_picture(str(SANKAR_CERT_PATH), Inches(1.35), Inches(3.85), width=Inches(7.90))
    add_text(s3, 1.30, 7.15, 8.00, 0.65, "Course: Future Forward: AI for Innovation (PLAN-FA448E08E2A9) — 09 Dec 2026", size=13, color=SLATE_700, align=PP_ALIGN.CENTER)

    # Frame 2: S Meera Yashmin (Actual uploaded certificate)
    add_text(s3, 10.70, 2.50, 8.00, 0.50, "Member 2: S Meera Yashmin (IBM SkillsBuild)", size=18, bold=True, color=PURPLE_DARK, align=PP_ALIGN.CENTER)
    if MEERA_CERT_PATH.exists():
        # Image is 1439x624 (ratio ~2.306). Width 7.90 -> Height ~3.43
        s3.shapes.add_picture(str(MEERA_CERT_PATH), Inches(10.75), Inches(3.35), width=Inches(7.90))
    add_text(s3, 10.70, 7.15, 8.00, 0.65, "Course: Use Generative AI for Software Development (ALM-COURSE_4058884) — 09 Dec 2026", size=13, color=SLATE_700, align=PP_ALIGN.CENTER)

    # ------------------------------------------------------------------
    # SLIDE 4 — PROBLEM STATEMENT
    # ------------------------------------------------------------------
    s4 = slides[3]
    add_box(s4, 3.65, 0.80, 15.60, 0.62, fill=TEAL_SOFT, border=TEAL_DARK, border_pt=1.2)
    add_text(s4, 3.80, 0.85, 15.30, 0.52, "Healthcare & Public Welfare  (Focus: Andhra Pradesh, India)", size=19, bold=True, color=TEAL_DARK, valign=MSO_ANCHOR.MIDDLE)

    add_box(s4, 4.95, 2.08, 14.30, 0.82, fill=WHITE, border=PURPLE_DARK, border_pt=1.2)
    add_text(s4, 5.10, 2.12, 14.00, 0.74, "Fragmented Patient Health Records and Poor Continuity of Personal Health Information", size=20, bold=True, color=PURPLE_DARK, valign=MSO_ANCHOR.MIDDLE)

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
    # SLIDE 5 — PROPOSED SOLUTION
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

    caps = [
        ("Personal & Family Profiles", ["Separate profiles for self, spouse, children, and parents.", "Blood group, allergies, conditions, and strict profile isolation."], TEAL_DARK),
        ("Medical Document Vault", ["Upload PDFs, images, or text; original files preserved locally.", "9 medical categories, SHA-256 duplicate & magic-byte checks."], TEAL_DARK),
        ("Local Extraction & Review", ["Local PDF/text parsing for dates, providers, labs, and meds.", "Human review required before confirming ai_extracted drafts."], PURPLE_DARK),
        ("Longitudinal Timeline", ["Chronological history with category, date, and search filters.", "Clear status badges: verified, confirmed, unverified, conflicting."], TEAL_DARK),
        ("AI Health Companion", ["Local Ollama SLM (qwen2.5:0.5b); Record Q&A vs General Education.", "Cites source records & dates; 108/112 emergency guardrails."], PURPLE_DARK),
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

    add_box(s5, 0.71, 10.48, 18.56, 0.48, fill=GREEN_SOFT, border=GREEN_DARK, border_pt=1.0)
    add_text(s5, 0.85, 10.48, 18.28, 0.48, "Useful Without AI: Core workflows (auth, profiles, upload, timeline, reminders, PDF export, sharing, clinician & admin portals) operate even when AI is stopped.", size=14, bold=True, color=GREEN_DARK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # ------------------------------------------------------------------
    # SLIDE 6 — ARCHITECTURE BLUEPRINT
    # ------------------------------------------------------------------
    s6 = slides[5]
    add_box(s6, 5.65, 0.78, 13.90, 0.62, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(s6, 5.80, 0.82, 13.60, 0.54, "100% Local-First Topology — Laptop-Hosted Backend + Android Over Local Wi-Fi (Zero Paid Cloud APIs)", size=15.5, bold=True, color=PURPLE_DARK, valign=MSO_ANCHOR.MIDDLE)

    add_card(
        s6, 0.45, 1.75, 4.20, 4.30,
        "Client Layer",
        [
            "• Android App (Kotlin + Compose, API 26+)",
            "  - Local SQLite cache & WorkManager sync",
            "  - Offline upload queue & notifications",
            "• Web SPA (Patient, Clinician, Admin)",
            "  - Clean accessible patient-first UI",
            "  - Light & Dark responsive themes",
        ],
        header_bg=TEAL_DARK,
        body_size=13,
    )
    add_arrow(s6, 4.75, 3.65, 0.48, 0.40, direction="right", color=TEAL_DARK)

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

    add_card(
        s6, 15.25, 1.75, 4.30, 4.30,
        "Local AI Layer (Ollama)",
        [
            "• qwen2.5:0.5b (Local Quantised SLM)",
            "• Profile-isolated RAG over records",
            "• Separated Record Q&A vs Education",
            "• Emergency (108/112) safety guardrails",
            "• AI availability check + 60s timeout",
            "• Deterministic fallback when AI off",
        ],
        header_bg=BLUE_DARK,
        body_size=13,
    )

    add_arrow(s6, 2.35, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)
    add_arrow(s6, 7.50, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)
    add_arrow(s6, 12.65, 6.18, 0.40, 0.55, direction="down", color=SLATE_700)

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
    # SLIDE 8 — AI AND IBM ECOSYSTEM (With IBM Logo + IBM Bob + SkillsBuild)
    # ------------------------------------------------------------------
    s8 = slides[7]
    if IBM_LOGO_PATH.exists():
        s8.shapes.add_picture(str(IBM_LOGO_PATH), Inches(17.15), Inches(0.55), width=Inches(2.25))

    add_box(s8, 0.52, 1.58, 18.90, 3.35, fill=WHITE, border=TEAL_DARK, border_pt=1.0)
    add_bullets(
        s8,
        0.70,
        1.68,
        9.20,
        3.15,
        [
            ("Local Quantised Model", "Ollama qwen2.5:0.5b (Apache 2.0, CPU/GPU-compatible local inference)."),
            ("Document Intelligence", "Assists classification, structured lab/medication extraction & uncertainty flagging."),
            ("Grounded Companion", "Summarises history, explains medical terms clearly, cites record dates & status."),
        ],
        size=14.5,
        space_after=8,
    )
    add_bullets(
        s8,
        10.10,
        1.68,
        9.15,
        3.15,
        [
            ("Safety Boundaries", "Never diagnoses, prescribes, alters doses, or replaces emergency care (108/112 notice)."),
            ("Deterministic Core", "Reminders, dates, calculations, RBAC, consent & conflict checks use deterministic code."),
            ("AI-Disabled Mode", "All core workflows continue if Ollama is stopped; status pill shows AI Online/Offline."),
        ],
        size=14.5,
        space_after=8,
    )

    add_box(s8, 0.52, 6.02, 18.90, 2.15, fill=WHITE, border=PURPLE_DARK, border_pt=1.0)
    add_bullets(
        s8,
        0.70,
        6.14,
        18.50,
        1.95,
        [
            ("IBM SkillsBuild (GLE)", "K K S B Sankar: 'Future Forward: AI for Innovation' (PLAN-FA448E08E2A9); S Meera Yashmin: 'Use Generative AI for Software Development' (ALM-COURSE_4058884) — both certificates on Slide 3."),
            ("IBM Bob", "Used for requirement analysis and requirement finalization."),
            ("IBM Granite (Evaluated)", "Evaluated Granite 3.1 Dense 2B (Apache 2.0) for local inference; qwen2.5:0.5b selected for fast local laptop execution."),
        ],
        size=14.5,
        space_after=8,
    )

    add_box(s8, 0.52, 9.26, 18.90, 1.50, fill=PURPLE_SOFT, border=PURPLE_DARK, border_pt=1.0)
    add_text(
        s8,
        0.70,
        9.34,
        18.50,
        1.32,
        "Yes. IBM Bob was used for requirement analysis and requirement finalization to structure JeevaCare's patient-first scope, module boundaries, and acceptance criteria. For actual software development, testing, and integration, we used agentic AI development tools such as Antigravity.",
        size=14.5,
        color=SLATE_900,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # ------------------------------------------------------------------
    # SLIDE 9 — PERSONAL STORY OR MOTIVATION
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
            ("Patient Understanding", "Medical reports are often filled with unfamiliar terms; patients deserve clear, source-backed explanations in accessible language."),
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
