package com.jeevacare.app.domain

import android.content.Context
import android.graphics.Color
import android.graphics.Paint
import android.graphics.pdf.PdfDocument
import com.jeevacare.app.data.ClinicianNote
import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.data.PatientProfile
import java.io.File
import java.time.Instant

object LocalPdfExporter {

    fun exportSummaryPdf(
        context: Context,
        title: String,
        profile: PatientProfile,
        records: List<HealthRecord>,
        notes: List<ClinicianNote> = emptyList(),
        filenamePrefix: String = "jeevacare-summary"
    ): File {
        val dir = File(context.filesDir, "exports").apply { mkdirs() }
        val outFile = File(dir, "$filenamePrefix-${profile.id.take(8)}-${System.currentTimeMillis()}.pdf")

        val doc = PdfDocument()
        val pageWidth = 595
        val pageHeight = 842
        val margin = 42f

        val titlePaint = Paint().apply { color = Color.rgb(15, 118, 110); textSize = 18f; isFakeBoldText = true }
        val h2Paint = Paint().apply { color = Color.rgb(46, 16, 101); textSize = 13f; isFakeBoldText = true }
        val bodyPaint = Paint().apply { color = Color.rgb(30, 41, 59); textSize = 10.5f }
        val mutedPaint = Paint().apply { color = Color.rgb(100, 116, 139); textSize = 9f }

        var pageNum = 1
        var page = doc.startPage(PdfDocument.PageInfo.Builder(pageWidth, pageHeight, pageNum).create())
        var canvas = page.canvas
        var y = 52f

        fun ensureSpace(needed: Float = 24f) {
            if (y + needed > pageHeight - 45f) {
                doc.finishPage(page)
                pageNum++
                page = doc.startPage(PdfDocument.PageInfo.Builder(pageWidth, pageHeight, pageNum).create())
                canvas = page.canvas
                y = 52f
            }
        }

        fun drawWrapped(text: String, paint: Paint, maxChars: Int = 78, step: Float = 14f) {
            val words = text.split(" ")
            var line = StringBuilder()
            for (w in words) {
                if (line.length + w.length + 1 > maxChars) {
                    ensureSpace(step)
                    canvas.drawText(line.toString(), margin, y, paint)
                    y += step
                    line = StringBuilder(w)
                } else {
                    if (line.isNotEmpty()) line.append(" ")
                    line.append(w)
                }
            }
            if (line.isNotEmpty()) {
                ensureSpace(step)
                canvas.drawText(line.toString(), margin, y, paint)
                y += step
            }
        }

        canvas.drawText(title, margin, y, titlePaint)
        y += 18f
        canvas.drawText("Generated locally (Standalone Android): ${Instant.now().toString().take(19)} UTC", margin, y, mutedPaint)
        y += 22f

        canvas.drawText("Patient Profile", margin, y, h2Paint)
        y += 16f
        drawWrapped("Name: ${profile.fullName} | Relationship: ${profile.relationshipType} | Blood Group: ${profile.bloodGroup ?: "N/A"}", bodyPaint)
        drawWrapped("Allergies: ${profile.allergies.joinToString(", ").ifEmpty { "None documented" }}", bodyPaint)
        drawWrapped("Conditions: ${profile.conditions.joinToString(", ").ifEmpty { "None documented" }}", bodyPaint)
        y += 10f

        val confirmed = records.filter { it.verificationStatus in listOf("clinician_verified", "patient_confirmed", "patient_entered") }
        val unverified = records.filter { it.verificationStatus in listOf("ai_extracted", "unverified", "conflicting") }

        ensureSpace(24f)
        canvas.drawText("Confirmed & Patient-Entered Records (${confirmed.size})", margin, y, h2Paint)
        y += 16f
        if (confirmed.isEmpty()) {
            drawWrapped("No confirmed records in this selection.", mutedPaint)
        } else {
            for (r in confirmed) {
                drawWrapped("[${r.eventDate}] (${r.recordType}) ${r.title} [${r.verificationStatus}] - ${r.summaryText.take(200)}", bodyPaint)
                y += 4f
            }
        }

        if (unverified.isNotEmpty()) {
            y += 8f
            ensureSpace(24f)
            canvas.drawText("Unverified / AI-Extracted Drafts (${unverified.size})", margin, y, h2Paint)
            y += 16f
            for (r in unverified) {
                drawWrapped("[${r.eventDate}] (${r.recordType}) ${r.title} [${r.verificationStatus}] - ${r.summaryText.take(200)}", bodyPaint)
                y += 4f
            }
        }

        if (notes.isNotEmpty()) {
            y += 8f
            ensureSpace(24f)
            canvas.drawText("Clinician Notes & Follow-ups (${notes.size})", margin, y, h2Paint)
            y += 16f
            for (n in notes) {
                drawWrapped("[${n.createdAt.take(10)}] ${n.noteText} (Follow-up: ${n.followUpDate ?: "None"})", bodyPaint)
                y += 4f
            }
        }

        y += 12f
        ensureSpace(24f)
        drawWrapped("Notice: Distinguishes confirmed records from unverified AI-extracted drafts. Generated on-device without cloud services; not a certified EMR.", mutedPaint)

        doc.finishPage(page)
        outFile.outputStream().use { doc.writeTo(it) }
        doc.close()
        return outFile
    }
}
