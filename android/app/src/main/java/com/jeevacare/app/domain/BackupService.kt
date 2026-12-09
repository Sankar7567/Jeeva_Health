package com.jeevacare.app.domain

import android.content.Context
import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.security.SecurityUtils
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.Instant

object BackupService {

    fun exportUserBackup(context: Context, db: LocalHealthDb, accountUserId: String): File {
        val profiles = db.getProfiles(accountUserId)
        val root = JSONObject()
        root.put("schema_version", 2)
        root.put("exported_at", Instant.now().toString())
        root.put("account_user_id", accountUserId)

        val profArr = JSONArray()
        for (p in profiles) {
            val po = JSONObject()
                .put("id", p.id)
                .put("full_name", p.fullName)
                .put("date_of_birth", p.dateOfBirth)
                .put("relationship_type", p.relationshipType)
                .put("blood_group", p.bloodGroup)
                .put("allergies", JSONArray(p.allergies))
                .put("conditions", JSONArray(p.conditions))

            val recArr = JSONArray()
            for (r in db.getRecords(p.id)) {
                recArr.put(
                    JSONObject()
                        .put("id", r.id)
                        .put("record_type", r.recordType)
                        .put("title", r.title)
                        .put("event_date", r.eventDate)
                        .put("provider_name", r.providerName)
                        .put("summary_text", r.summaryText)
                        .put("verification_status", r.verificationStatus)
                        .put("source_origin", r.sourceOrigin)
                )
            }
            po.put("records", recArr)
            profArr.put(po)
        }
        root.put("profiles", profArr)

        val payloadStr = root.toString(2)
        val wrapper = JSONObject()
            .put("sha256", SecurityUtils.sha256Text(payloadStr))
            .put("payload", root)

        val dir = File(context.filesDir, "backups").apply { mkdirs() }
        val out = File(dir, "jeevacare-backup-${System.currentTimeMillis()}.json")
        out.writeText(wrapper.toString(2), Charsets.UTF_8)
        db.logAudit(accountUserId, "patient", "backup_exported", "backup")
        return out
    }

    fun restoreUserBackup(db: LocalHealthDb, accountUserId: String, jsonText: String): Result<Int> = runCatching {
        val wrapper = JSONObject(jsonText)
        val expectedHash = wrapper.getString("sha256")
        val payload = wrapper.getJSONObject("payload")
        val actualHash = SecurityUtils.sha256Text(payload.toString(2))
        require(expectedHash == actualHash) { "Backup integrity checksum mismatch" }

        val existingProfiles = db.getProfiles(accountUserId).associateBy { it.fullName.lowercase() }
        val profArr = payload.getJSONArray("profiles")
        var importedRecords = 0

        for (i in 0 until profArr.length()) {
            val po = profArr.getJSONObject(i)
            val name = po.getString("full_name")
            val targetProfile = existingProfiles[name.lowercase()] ?: db.createProfile(
                accountUserId = accountUserId,
                fullName = name,
                dob = if (po.isNull("date_of_birth")) null else po.optString("date_of_birth"),
                rel = po.optString("relationship_type", "self"),
                blood = if (po.isNull("blood_group")) null else po.optString("blood_group"),
                allergies = emptyList(),
                conditions = emptyList()
            )

            val existingRecIds = db.getRecords(targetProfile.id).map { it.id }.toSet()
            val recArr = po.optJSONArray("records") ?: JSONArray()
            for (j in 0 until recArr.length()) {
                val ro = recArr.getJSONObject(j)
                val rid = ro.getString("id")
                if (rid !in existingRecIds) {
                    db.insertRecord(
                        HealthRecord(
                            id = rid,
                            profileId = targetProfile.id,
                            recordType = ro.getString("record_type"),
                            title = ro.getString("title"),
                            eventDate = ro.getString("event_date"),
                            providerName = if (ro.isNull("provider_name")) null else ro.optString("provider_name"),
                            summaryText = ro.optString("summary_text", ""),
                            verificationStatus = ro.optString("verification_status", "patient_entered"),
                            sourceOrigin = ro.optString("source_origin", "patient")
                        ),
                        emptyList(),
                        accountUserId
                    )
                    importedRecords++
                }
            }
        }
        db.logAudit(accountUserId, "patient", "backup_restored", "backup")
        importedRecords
    }
}
