package com.jeevacare.app.domain

import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.data.LabMeasurement
import java.time.LocalDate
import java.util.UUID

data class DocPipelineResult(
    val canonicalMime: String,
    val ocrStatus: String,
    val ocrText: String,
    val category: String,
    val documentDate: String?,
    val providerName: String?,
    val labs: List<LabMeasurement>,
    val confidence: Double,
    val conflicts: List<String>
)

object LocalDocIntelligence {

    fun validateMagic(bytes: ByteArray, declaredMime: String, filename: String): String {
        if (bytes.size >= 4 && bytes[0] == '%'.code.toByte() && bytes[1] == 'P'.code.toByte() && bytes[2] == 'D'.code.toByte() && bytes[3] == 'F'.code.toByte()) {
            return "application/pdf"
        }
        if (bytes.size >= 4 && bytes[0] == 0x89.toByte() && bytes[1] == 'P'.code.toByte() && bytes[2] == 'N'.code.toByte() && bytes[3] == 'G'.code.toByte()) {
            return "image/png"
        }
        if (bytes.size >= 3 && bytes[0] == 0xFF.toByte() && bytes[1] == 0xD8.toByte() && bytes[2] == 0xFF.toByte()) {
            return "image/jpeg"
        }
        if (declaredMime == "text/plain" || filename.lowercase().endsWith(".txt")) {
            return "text/plain"
        }
        error("Unsupported file format. Allowed: PDF, PNG, JPEG, UTF-8 TXT.")
    }

    fun extractText(bytes: ByteArray, mime: String): Pair<String, String> {
        if (mime == "text/plain") {
            return bytes.toString(Charsets.UTF_8) to "completed"
        }
        if (mime == "application/pdf") {
            // Lightweight local extraction of uncompressed PDF literal text runs
            val raw = bytes.toString(Charsets.ISO_8859_1)
            val matches = Regex("""\(([^()]{3,120})\)""").findAll(raw).map { it.groupValues[1] }.toList()
            val joined = matches.joinToString("\n").trim()
            return if (joined.length >= 20) joined to "completed" else "" to "ocr_unavailable_for_scanned_pdf"
        }
        return "" to "ocr_engine_not_installed_manual_review_required"
    }

    fun process(
        bytes: ByteArray,
        declaredMime: String,
        filename: String,
        profileId: String,
        recordId: String,
        existingRecords: List<HealthRecord>
    ): DocPipelineResult {
        val mime = validateMagic(bytes, declaredMime, filename)
        val (text, ocrStatus) = extractText(bytes, mime)
        val lower = text.lowercase()

        val catKeywords = mapOf(
            "prescription" to listOf("rx", "tab.", "cap.", "tablet", "mg", "twice daily", "prescription"),
            "lab_report" to listOf("hba1c", "glucose", "hemoglobin", "cholesterol", "mg/dl", "reference range", "lab"),
            "discharge_summary" to listOf("discharge summary", "admitted", "discharged"),
            "consultation_note" to listOf("chief complaint", "consultation", "assessment"),
            "imaging_report" to listOf("x-ray", "ultrasound", "mri", "ct scan", "radiology"),
            "vaccination_record" to listOf("vaccine", "vaccination", "dose"),
            "referral_letter" to listOf("referral", "referred to"),
            "medical_certificate" to listOf("medical certificate", "fit to resume")
        )
        var bestCat = "other"
        var bestScore = 0
        for ((cat, kws) in catKeywords) {
            val s = kws.count { lower.contains(it) }
            if (s > bestScore) {
                bestScore = s
                bestCat = cat
            }
        }
        val confidence = if (text.isBlank()) 0.0 else minOf(0.95, 0.45 + bestScore * 0.12)

        val dateMatch = Regex("""\b(20\d{2}|19\d{2})-(\d{2})-(\d{2})\b""").find(text)
        val docDate = dateMatch?.value

        val provider = text.lines().take(10).firstOrNull { line ->
            val l = line.lowercase()
            listOf("hospital", "clinic", "diagnostics", "lab", "dr.").any { l.contains(it) }
        }?.trim()?.take(150)

        val labRegex = Regex(
            """(?m)^([A-Za-z][A-Za-z0-9\s\-/()]{2,36}?)\s*[:\-]?\s+(\d+(?:\.\d+)?)\s*(mg/dL|g/dL|mmol/L|%|U/L|mmHg)?(?:\s*\((?:Ref|Normal|Range)?[:\s]*([^)]+)\))?""",
            RegexOption.IGNORE_CASE
        )
        val labs = mutableListOf<LabMeasurement>()
        val seen = mutableSetOf<String>()
        val measuredDate = docDate ?: LocalDate.now().toString()
        for (m in labRegex.findAll(text)) {
            val name = m.groupValues[1].trim(' ', ':', '-')
            if (name.lowercase() in setOf("date", "age", "phone", "id", "page") || !seen.add(name.lowercase())) continue
            val valStr = m.groupValues[2]
            labs.add(
                LabMeasurement(
                    id = UUID.randomUUID().toString(),
                    recordId = recordId,
                    profileId = profileId,
                    testName = name,
                    valueNumeric = valStr.toDoubleOrNull(),
                    valueText = valStr,
                    unit = m.groupValues[3].takeIf { it.isNotBlank() },
                    referenceRange = m.groupValues[4].takeIf { it.isNotBlank() },
                    measuredAt = measuredDate,
                    verificationStatus = "ai_extracted"
                )
            )
        }

        val conflicts = mutableListOf<String>()
        if (docDate != null && labs.isNotEmpty()) {
            for (r in existingRecords) {
                if (r.eventDate == docDate && r.recordType == "lab_test") {
                    conflicts.add("Existing lab record '${r.title}' on $docDate; verify values.")
                }
            }
        }

        return DocPipelineResult(
            canonicalMime = mime,
            ocrStatus = ocrStatus,
            ocrText = text,
            category = bestCat,
            documentDate = docDate,
            providerName = provider,
            labs = labs.take(15),
            confidence = confidence,
            conflicts = conflicts
        )
    }
}
