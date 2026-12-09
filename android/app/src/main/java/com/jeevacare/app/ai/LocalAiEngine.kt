package com.jeevacare.app.ai

import com.jeevacare.app.data.AICitation
import com.jeevacare.app.data.AIResponse
import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.data.PatientProfile

object LocalAiEngine {

    private val emergencyKeywords = listOf(
        "chest pain", "shortness of breath", "difficulty breathing",
        "severe bleeding", "unconscious", "stroke", "seizure", "suicidal", "heart attack"
    )
    private val unsafeKeywords = listOf(
        "prescribe", "stop taking", "change my dose", "increase dose", "decrease dose", "diagnose me"
    )

    fun ask(db: LocalHealthDb, profile: PatientProfile, question: String, mode: String): AIResponse {
        val qLower = question.lowercase()
        if (emergencyKeywords.any { qLower.contains(it) }) {
            val msg = "URGENT CARE NOTICE: You mentioned potentially urgent symptoms. Please seek immediate medical attention or call local emergency services (108 / 112). JeevaCare cannot evaluate medical emergencies."
            db.saveAiTurn(profile.id, mode, question, msg, emptyList(), null, false)
            return AIResponse(msg, false, null, emptyList())
        }
        if (unsafeKeywords.any { qLower.contains(it) }) {
            val msg = "SAFETY BOUNDARY: JeevaCare cannot diagnose conditions, prescribe medications, or advise changing or stopping prescribed doses. Please consult your treating clinician."
            db.saveAiTurn(profile.id, mode, question, msg, emptyList(), null, false)
            return AIResponse(msg, false, null, emptyList())
        }

        if (mode == "general_education") {
            val ans = "[General Health Education — On-Device Mode]\n" +
                "Your question is separated from personal medical records. On-device neural LLM weights are not currently active, " +
                "so please review your verified records or consult a clinician for personalised guidance."
            db.saveAiTurn(profile.id, mode, question, ans, emptyList(), null, false)
            return AIResponse(ans, false, null, emptyList())
        }

        // Record-Based Q&A: profile-isolated local retrieval
        val records = db.getRecords(profile.id)
        if (records.isEmpty()) {
            val ans = "No health records are currently stored for ${profile.fullName}. Upload a document or add a manual record first."
            db.saveAiTurn(profile.id, mode, question, ans, emptyList(), null, false)
            return AIResponse(ans, false, null, emptyList())
        }

        val terms = qLower.split(Regex("\\s+")).map { it.trim('.', ',', '?', '!') }.filter { it.length > 2 }.toSet()
        val matched: List<HealthRecord> = records
            .map { r ->
                val hay = "${r.title} ${r.recordType} ${r.summaryText} ${r.providerName ?: ""}".lowercase()
                terms.count { hay.contains(it) } to r
            }
            .sortedByDescending { it.first }
            .filter { it.first > 0 }
            .map { it.second }
            .ifEmpty { records.take(5) }
            .take(5)

        val citations = matched.map { AICitation(it.id, it.title, it.eventDate, it.verificationStatus) }
        val bullets = matched.joinToString("\n") { "• [${it.eventDate}] ${it.title} (${it.verificationStatus}): ${it.summaryText.take(180)}" }
        val ans = "[On-Device Grounded Record Summary — ${profile.fullName}]\n$bullets\n\nNote: Deterministic local retrieval shown; on-device GGUF LLM inference is not active."
        db.saveAiTurn(profile.id, mode, question, ans, citations.map { it.recordId }, null, false)
        return AIResponse(ans, false, null, citations)
    }
}
