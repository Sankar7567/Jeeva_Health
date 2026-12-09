const STRINGS = {
  en: {
    app_title: "JeevaCare",
    subtitle: "Local-First Personal Health Companion",
    login: "Sign In",
    register: "Create Account",
    logout: "Sign Out",
    nav_overview: "Overview",
    nav_profiles: "Family Profiles",
    nav_documents: "Documents & OCR",
    nav_timeline: "Health Timeline",
    nav_insights: "Health Insights",
    nav_companion: "AI Companion",
    nav_reminders: "Reminders",
    nav_sharing: "Sharing & Export",
    nav_clinician: "Shared Patients",
    nav_admin_users: "Users & Roles",
    nav_admin_audit: "Audit Logs",
    nav_admin_system: "System & AI",
    active_profile: "Active Profile",
    ai_online: "AI Online",
    ai_offline: "AI Offline (Core Features Active)",
    empty_records: "No health records documented yet for this profile.",
    confirm_record: "Confirm Record",
    export_pdf: "Export PDF Summary",
  },
  te: {
    app_title: "జీవకేర్ (JeevaCare)",
    subtitle: "స్థానిక-మొదటి వ్యక్తిగత ఆరోగ్య సహాయకుడు",
    login: "సైన్ ఇన్",
    register: "ఖాతా సృష్టించండి",
    logout: "సైన్ అవుట్",
    nav_overview: "అవలోకనం",
    nav_profiles: "కుటుంబ ప్రొఫైల్స్",
    nav_documents: "పత్రాలు & OCR",
    nav_timeline: "ఆరోగ్య టైమ్‌లైన్",
    nav_insights: "ఆరోగ్య విశ్లేషణ",
    nav_companion: "AI సహాయకుడు",
    nav_reminders: "రిమైండర్లు",
    nav_sharing: "షేరింగ్ & PDF",
    nav_clinician: "షేర్ చేసిన రోగులు",
    nav_admin_users: "వినియోగదారులు & పాత్రలు",
    nav_admin_audit: "ఆడిట్ లాగ్స్",
    nav_admin_system: "సిస్టమ్ & AI",
    active_profile: "ప్రస్తుత ప్రొఫైల్",
    ai_online: "AI అందుబాటులో ఉంది",
    ai_offline: "AI ఆఫ్‌లైన్ (ప్రధాన ఫీచర్లు పనిచేస్తున్నాయి)",
    empty_records: "ఈ ప్రొఫైల్ కోసం ఇంకా ఆరోగ్య రికార్డులు నమోదు కాలేదు.",
    confirm_record: "రికార్డును నిర్ధారించండి",
    export_pdf: "PDF సారాంశం డౌన్‌లోడ్",
  },
};

export function t(lang, key) {
  const dict = STRINGS[lang] || STRINGS.en;
  if (key in dict) return dict[key];
  if (lang !== "en") return `[TE-missing: ${key}]`;
  return key;
}
