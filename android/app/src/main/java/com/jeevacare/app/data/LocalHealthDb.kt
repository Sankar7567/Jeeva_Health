package com.jeevacare.app.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import com.jeevacare.app.security.SecurityUtils
import org.json.JSONArray
import java.time.Instant
import java.time.temporal.ChronoUnit
import java.util.UUID

class LocalHealthDb(context: Context) : SQLiteOpenHelper(context, "jeevacare_standalone.db", null, 2) {

    override fun onConfigure(db: SQLiteDatabase) {
        super.onConfigure(db)
        db.setForeignKeyConstraintsEnabled(true)
    }

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("""
            CREATE TABLE users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'patient',
                is_active INTEGER NOT NULL DEFAULT 1,
                recovery_code_hash TEXT,
                facility_name TEXT,
                specialty TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT UNIQUE NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE patient_profiles (
                id TEXT PRIMARY KEY,
                account_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                full_name TEXT NOT NULL,
                date_of_birth TEXT,
                relationship_type TEXT NOT NULL DEFAULT 'self',
                blood_group TEXT,
                allergies_json TEXT NOT NULL DEFAULT '[]',
                conditions_json TEXT NOT NULL DEFAULT '[]',
                emergency_contact TEXT,
                is_demo_data INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE documents (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                original_filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                file_size_bytes INTEGER NOT NULL,
                sha256_hash TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'other',
                document_date TEXT,
                provider_name TEXT,
                ocr_status TEXT NOT NULL DEFAULT 'pending',
                ocr_text TEXT,
                extraction_confidence REAL NOT NULL DEFAULT 0.0,
                duplicate_of_document_id TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE health_records (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                source_document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
                record_type TEXT NOT NULL,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                provider_name TEXT,
                summary_text TEXT NOT NULL DEFAULT '',
                verification_status TEXT NOT NULL DEFAULT 'patient_entered',
                source_origin TEXT NOT NULL DEFAULT 'patient',
                conflict_notes TEXT,
                verified_by_user_id TEXT,
                verified_at TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE record_revisions (
                id TEXT PRIMARY KEY,
                record_id TEXT NOT NULL REFERENCES health_records(id) ON DELETE CASCADE,
                field_name TEXT NOT NULL,
                previous_value TEXT,
                new_value TEXT,
                edited_by_user_id TEXT,
                verification_status_after TEXT NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE lab_measurements (
                id TEXT PRIMARY KEY,
                record_id TEXT NOT NULL REFERENCES health_records(id) ON DELETE CASCADE,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                test_name TEXT NOT NULL,
                value_numeric REAL,
                value_text TEXT NOT NULL,
                unit TEXT,
                reference_range TEXT,
                measured_at TEXT NOT NULL,
                verification_status TEXT NOT NULL DEFAULT 'unverified'
            )
        """)
        db.execSQL("""
            CREATE TABLE reminders (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                reminder_type TEXT NOT NULL,
                title TEXT NOT NULL,
                instructions TEXT,
                schedule_time TEXT NOT NULL,
                repeat_rule TEXT NOT NULL DEFAULT 'once',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE reminder_logs (
                id TEXT PRIMARY KEY,
                reminder_id TEXT NOT NULL REFERENCES reminders(id) ON DELETE CASCADE,
                action TEXT NOT NULL,
                action_at TEXT NOT NULL,
                notes TEXT
            )
        """)
        db.execSQL("""
            CREATE TABLE consent_shares (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                granted_by_user_id TEXT NOT NULL,
                clinician_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                allowed_record_ids_json TEXT NOT NULL DEFAULT '[]',
                purpose TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE clinician_notes (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                clinician_user_id TEXT,
                consent_share_id TEXT NOT NULL REFERENCES consent_shares(id) ON DELETE CASCADE,
                note_text TEXT NOT NULL,
                follow_up_date TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE ai_conversations (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
                mode TEXT NOT NULL,
                user_message TEXT NOT NULL,
                assistant_response TEXT NOT NULL,
                cited_record_ids_json TEXT NOT NULL DEFAULT '[]',
                ai_model_used TEXT,
                ai_available INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE audit_logs (
                id TEXT PRIMARY KEY,
                actor_user_id TEXT,
                actor_role TEXT NOT NULL,
                action TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                resource_id TEXT,
                profile_id TEXT,
                outcome TEXT NOT NULL DEFAULT 'success',
                created_at TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE system_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        seedDemoIfEmpty(db)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        if (oldVersion < 2) {
            val tables = listOf(
                "system_settings", "audit_logs", "ai_conversations", "clinician_notes",
                "consent_shares", "reminder_logs", "reminders", "lab_measurements",
                "record_revisions", "health_records", "documents", "patient_profiles",
                "sessions", "users"
            )
            for (t in tables) db.execSQL("DROP TABLE IF EXISTS $t")
            onCreate(db)
        }
    }

    fun seedDemoIfEmpty(db: SQLiteDatabase = writableDatabase) {
        val count = db.rawQuery("SELECT COUNT(*) FROM users", null).use {
            if (it.moveToFirst()) it.getInt(0) else 0
        }
        if (count > 0) return

        val now = Instant.now()
        val nowIso = now.toString()
        val patUserId = "demo-patient-user"
        val clinUserId = "demo-clinician-user"
        val admUserId = "demo-admin-user"

        fun insertUser(id: String, email: String, name: String, pw: String, role: String, fac: String?, spec: String?) {
            val cv = ContentValues().apply {
                put("id", id)
                put("email", email)
                put("full_name", name)
                put("password_hash", SecurityUtils.hashPassword(pw))
                put("role", role)
                put("is_active", 1)
                put("facility_name", fac)
                put("specialty", spec)
                put("created_at", nowIso)
            }
            db.insert("users", null, cv)
        }

        insertUser(patUserId, "patient@jeevacare.local", "Ramesh Rao (Demo Patient)", "DemoPatient@123", "patient", null, null)
        insertUser(clinUserId, "clinician@jeevacare.local", "Dr. Anitha Devi (Demo Clinician)", "DemoClinician@123", "clinician", "Vijayawada Community Health Clinic (Demo)", "General Medicine")
        insertUser(admUserId, "admin@jeevacare.local", "JeevaCare Local Admin", "DemoAdmin@123", "admin", "Standalone Device Node", null)

        val p1 = "demo-profile-ramesh"
        val p2 = "demo-profile-lakshmi"
        db.insert("patient_profiles", null, ContentValues().apply {
            put("id", p1)
            put("account_user_id", patUserId)
            put("full_name", "Ramesh Rao (Demo)")
            put("date_of_birth", "1978-05-14")
            put("relationship_type", "self")
            put("blood_group", "O+")
            put("allergies_json", JSONArray(listOf("Penicillin (rash)")).toString())
            put("conditions_json", JSONArray(listOf("Type 2 Diabetes Mellitus", "Mild Hypertension")).toString())
            put("emergency_contact", "Lakshmi Rao (+91-90000-00002)")
            put("is_demo_data", 1)
            put("created_at", nowIso)
        })
        db.insert("patient_profiles", null, ContentValues().apply {
            put("id", p2)
            put("account_user_id", patUserId)
            put("full_name", "Lakshmi Rao (Demo Dependent)")
            put("date_of_birth", "1953-11-02")
            put("relationship_type", "parent")
            put("blood_group", "A+")
            put("allergies_json", "[]")
            put("conditions_json", JSONArray(listOf("Osteoarthritis")).toString())
            put("emergency_contact", "Ramesh Rao (+91-90000-00001)")
            put("is_demo_data", 1)
            put("created_at", nowIso)
        })

        val r1 = "demo-rec-1"
        val r2 = "demo-rec-2"
        val r3 = "demo-rec-3"
        fun addRec(id: String, pid: String, type: String, title: String, dt: String, prov: String, sum: String, vstat: String, orig: String) {
            db.insert("health_records", null, ContentValues().apply {
                put("id", id); put("profile_id", pid); put("record_type", type); put("title", title)
                put("event_date", dt); put("provider_name", prov); put("summary_text", sum)
                put("verification_status", vstat); put("source_origin", orig); put("created_at", nowIso)
            })
        }
        addRec(r1, p1, "lab_test", "Baseline HbA1c & Fasting Glucose (Demo)", "2026-06-10", "Guntur Diagnostic Lab (Demo)", "HbA1c: 7.4 % (Ref: 4.0 - 5.6 %); Fasting Glucose: 138 mg/dL", "clinician_verified", "clinician")
        addRec(r2, p1, "lab_test", "Follow-up HbA1c & Fasting Glucose (Demo)", "2026-11-15", "Guntur Diagnostic Lab (Demo)", "HbA1c: 6.7 % (Ref: 4.0 - 5.6 %); Fasting Glucose: 116 mg/dL", "patient_confirmed", "ai")
        addRec(r3, p1, "prescription", "Outpatient Rx — Metformin & Amlodipine (Demo)", "2026-11-18", "Dr. Anitha Devi (Demo)", "Tab. Metformin 500 mg twice daily after meals; Tab. Amlodipine 5 mg once daily.", "patient_confirmed", "patient")

        fun addLab(recId: String, pid: String, name: String, num: Double, txt: String, unit: String, ref: String, dt: String, vstat: String) {
            db.insert("lab_measurements", null, ContentValues().apply {
                put("id", UUID.randomUUID().toString()); put("record_id", recId); put("profile_id", pid)
                put("test_name", name); put("value_numeric", num); put("value_text", txt); put("unit", unit)
                put("reference_range", ref); put("measured_at", dt); put("verification_status", vstat)
            })
        }
        addLab(r1, p1, "HbA1c", 7.4, "7.4", "%", "4.0 - 5.6 %", "2026-06-10", "clinician_verified")
        addLab(r1, p1, "Fasting Glucose", 138.0, "138", "mg/dL", "70 - 100 mg/dL", "2026-06-10", "clinician_verified")
        addLab(r2, p1, "HbA1c", 6.7, "6.7", "%", "4.0 - 5.6 %", "2026-11-15", "patient_confirmed")
        addLab(r2, p1, "Fasting Glucose", 116.0, "116", "mg/dL", "70 - 100 mg/dL", "2026-11-15", "patient_confirmed")

        db.insert("reminders", null, ContentValues().apply {
            put("id", UUID.randomUUID().toString())
            put("profile_id", p1)
            put("reminder_type", "medication")
            put("title", "Metformin 500 mg (Evening)")
            put("instructions", "Take after dinner as documented in prescription")
            put("schedule_time", now.plus(2, ChronoUnit.HOURS).toString())
            put("repeat_rule", "daily")
            put("status", "active")
            put("created_at", nowIso)
        })

        db.insert("consent_shares", null, ContentValues().apply {
            put("id", "demo-share-1")
            put("profile_id", p1)
            put("granted_by_user_id", patUserId)
            put("clinician_user_id", clinUserId)
            put("allowed_record_ids_json", JSONArray(listOf(r1, r2, r3)).toString())
            put("purpose", "Follow-up diabetes review (Demo)")
            put("expires_at", now.plus(72, ChronoUnit.HOURS).toString())
            put("created_at", nowIso)
        })
    }

    // --- Audit ---
    fun logAudit(actorUserId: String?, actorRole: String, action: String, resourceType: String, resourceId: String? = null, profileId: String? = null, outcome: String = "success") {
        writableDatabase.insert("audit_logs", null, ContentValues().apply {
            put("id", UUID.randomUUID().toString())
            put("actor_user_id", actorUserId)
            put("actor_role", actorRole)
            put("action", action)
            put("resource_type", resourceType)
            put("resource_id", resourceId)
            put("profile_id", profileId)
            put("outcome", outcome)
            put("created_at", Instant.now().toString())
        })
    }

    fun getAuditLogs(limit: Int = 100): List<AuditLogItem> {
        val out = mutableListOf<AuditLogItem>()
        readableDatabase.rawQuery("SELECT id, actor_role, action, resource_type, outcome, created_at FROM audit_logs ORDER BY created_at DESC LIMIT ?", arrayOf(limit.toString())).use { c ->
            while (c.moveToNext()) {
                out.add(AuditLogItem(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4), c.getString(5)))
            }
        }
        return out
    }

    // --- Auth ---
    fun registerPatient(fullName: String, email: String, password: String): Result<Pair<UserAccount, String>> = runCatching {
        val cleanEmail = email.trim().lowercase()
        val exists = readableDatabase.rawQuery("SELECT id FROM users WHERE email = ?", arrayOf(cleanEmail)).use { it.moveToFirst() }
        if (exists) error("Email already registered on this device")

        val uid = UUID.randomUUID().toString()
        val recoveryCode = SecurityUtils.generateRecoveryCode()
        val nowIso = Instant.now().toString()
        writableDatabase.insert("users", null, ContentValues().apply {
            put("id", uid)
            put("email", cleanEmail)
            put("full_name", fullName.trim())
            put("password_hash", SecurityUtils.hashPassword(password))
            put("role", "patient")
            put("is_active", 1)
            put("recovery_code_hash", SecurityUtils.hashPassword(recoveryCode))
            put("created_at", nowIso)
        })
        logAudit(uid, "patient", "user_registered_standalone", "user", uid)
        UserAccount(uid, cleanEmail, fullName.trim(), "patient", true) to recoveryCode
    }

    fun login(email: String, password: String): Result<Pair<UserAccount, String>> = runCatching {
        val cleanEmail = email.trim().lowercase()
        readableDatabase.rawQuery("SELECT id, email, full_name, password_hash, role, is_active, facility_name, specialty FROM users WHERE email = ?", arrayOf(cleanEmail)).use { c ->
            if (!c.moveToFirst()) {
                logAudit(null, "anonymous", "login_failed", "session", outcome = "denied")
                error("Invalid email or password")
            }
            val uid = c.getString(0)
            val pwHash = c.getString(3)
            val role = c.getString(4)
            val active = c.getInt(5) == 1
            if (!SecurityUtils.verifyPassword(password, pwHash)) {
                logAudit(uid, role, "login_failed", "session", uid, outcome = "denied")
                error("Invalid email or password")
            }
            if (!active) error("Account is deactivated")

            val rawToken = SecurityUtils.generateToken()
            val now = Instant.now()
            writableDatabase.insert("sessions", null, ContentValues().apply {
                put("id", UUID.randomUUID().toString())
                put("user_id", uid)
                put("token_hash", SecurityUtils.sha256Text(rawToken))
                put("expires_at", now.plus(72, ChronoUnit.HOURS).toString())
                put("created_at", now.toString())
            })
            logAudit(uid, role, "user_login_standalone", "session", uid)
            UserAccount(uid, c.getString(1), c.getString(2), role, true, c.getString(6), c.getString(7)) to rawToken
        }
    }

    fun getUserByToken(rawToken: String?): UserAccount? {
        if (rawToken.isNullOrBlank()) return null
        val th = SecurityUtils.sha256Text(rawToken)
        readableDatabase.rawQuery(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.is_active, u.facility_name, u.specialty, s.expires_at, s.revoked_at
            FROM sessions s JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
            """.trimIndent(),
            arrayOf(th)
        ).use { c ->
            if (!c.moveToFirst()) return null
            val revoked = !c.isNull(8)
            val exp = Instant.parse(c.getString(7))
            if (revoked || exp.isBefore(Instant.now()) || c.getInt(4) != 1) return null
            return UserAccount(c.getString(0), c.getString(1), c.getString(2), c.getString(3), true, c.getString(5), c.getString(6))
        }
    }

    fun logout(rawToken: String?) {
        if (rawToken.isNullOrBlank()) return
        val th = SecurityUtils.sha256Text(rawToken)
        writableDatabase.update("sessions", ContentValues().apply { put("revoked_at", Instant.now().toString()) }, "token_hash = ?", arrayOf(th))
    }

    fun resetPasswordWithRecoveryCode(email: String, code: String, newPassword: String): Result<Unit> = runCatching {
        val cleanEmail = email.trim().lowercase()
        readableDatabase.rawQuery("SELECT id, recovery_code_hash, role FROM users WHERE email = ?", arrayOf(cleanEmail)).use { c ->
            if (!c.moveToFirst()) error("Account not found")
            val uid = c.getString(0)
            val recHash = c.getString(1) ?: error("No recovery code set for this account")
            if (!SecurityUtils.verifyPassword(code.trim(), recHash)) error("Invalid recovery code")
            writableDatabase.update("users", ContentValues().apply { put("password_hash", SecurityUtils.hashPassword(newPassword)) }, "id = ?", arrayOf(uid))
            writableDatabase.update("sessions", ContentValues().apply { put("revoked_at", Instant.now().toString()) }, "user_id = ? AND revoked_at IS NULL", arrayOf(uid))
            logAudit(uid, c.getString(2), "password_reset_standalone", "user", uid)
        }
    }

    // --- Profiles ---
    private fun parseJsonList(raw: String?): List<String> {
        if (raw.isNullOrBlank()) return emptyList()
        val arr = JSONArray(raw)
        return (0 until arr.length()).map { arr.getString(it) }
    }

    fun getProfiles(accountUserId: String): List<PatientProfile> {
        val out = mutableListOf<PatientProfile>()
        readableDatabase.rawQuery(
            "SELECT id, account_user_id, full_name, date_of_birth, relationship_type, blood_group, allergies_json, conditions_json, emergency_contact, is_demo_data FROM patient_profiles WHERE account_user_id = ? ORDER BY created_at ASC",
            arrayOf(accountUserId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(
                    PatientProfile(
                        id = c.getString(0),
                        accountUserId = c.getString(1),
                        fullName = c.getString(2),
                        dateOfBirth = c.getString(3),
                        relationshipType = c.getString(4),
                        bloodGroup = c.getString(5),
                        allergies = parseJsonList(c.getString(6)),
                        conditions = parseJsonList(c.getString(7)),
                        emergencyContact = c.getString(8),
                        isDemoData = c.getInt(9) == 1
                    )
                )
            }
        }
        return out
    }

    fun createProfile(accountUserId: String, fullName: String, dob: String?, rel: String, blood: String?, allergies: List<String>, conditions: List<String>): PatientProfile {
        val id = UUID.randomUUID().toString()
        writableDatabase.insert("patient_profiles", null, ContentValues().apply {
            put("id", id)
            put("account_user_id", accountUserId)
            put("full_name", fullName.trim())
            put("date_of_birth", dob?.takeIf { it.isNotBlank() })
            put("relationship_type", rel)
            put("blood_group", blood?.takeIf { it.isNotBlank() })
            put("allergies_json", JSONArray(allergies).toString())
            put("conditions_json", JSONArray(conditions).toString())
            put("created_at", Instant.now().toString())
        })
        logAudit(accountUserId, "patient", "profile_created", "patient_profile", id, id)
        return PatientProfile(id, accountUserId, fullName.trim(), dob, rel, blood, allergies, conditions)
    }

    // --- Documents ---
    fun getDocuments(profileId: String): List<StoredDocument> {
        val out = mutableListOf<StoredDocument>()
        readableDatabase.rawQuery(
            "SELECT id, profile_id, original_filename, stored_path, mime_type, file_size_bytes, sha256_hash, category, document_date, provider_name, ocr_status, ocr_text, extraction_confidence, duplicate_of_document_id, created_at FROM documents WHERE profile_id = ? ORDER BY created_at DESC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(
                    StoredDocument(
                        c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4),
                        c.getLong(5), c.getString(6), c.getString(7), c.getString(8), c.getString(9),
                        c.getString(10), c.getString(11), c.getDouble(12), c.getString(13), c.getString(14)
                    )
                )
            }
        }
        return out
    }

    fun findDuplicateDocId(profileId: String, sha256: String): String? {
        readableDatabase.rawQuery("SELECT id FROM documents WHERE profile_id = ? AND sha256_hash = ? LIMIT 1", arrayOf(profileId, sha256)).use { c ->
            return if (c.moveToFirst()) c.getString(0) else null
        }
    }

    fun insertDocument(doc: StoredDocument, actorUserId: String) {
        writableDatabase.insert("documents", null, ContentValues().apply {
            put("id", doc.id); put("profile_id", doc.profileId); put("original_filename", doc.originalFilename)
            put("stored_path", doc.storedPath); put("mime_type", doc.mimeType); put("file_size_bytes", doc.fileSizeBytes)
            put("sha256_hash", doc.sha256Hash); put("category", doc.category); put("document_date", doc.documentDate)
            put("provider_name", doc.providerName); put("ocr_status", doc.ocrStatus); put("ocr_text", doc.ocrText)
            put("extraction_confidence", doc.extractionConfidence); put("duplicate_of_document_id", doc.duplicateOfDocumentId)
            put("created_at", doc.createdAt)
        })
        logAudit(actorUserId, "patient", "document_stored_locally", "document", doc.id, doc.profileId)
    }

    fun deleteDocument(docId: String, profileId: String, actorUserId: String) {
        writableDatabase.delete("documents", "id = ? AND profile_id = ?", arrayOf(docId, profileId))
        logAudit(actorUserId, "patient", "document_deleted", "document", docId, profileId)
    }

    // --- Records & Lab Measurements ---
    fun getRecords(profileId: String): List<HealthRecord> {
        val out = mutableListOf<HealthRecord>()
        readableDatabase.rawQuery(
            "SELECT id, profile_id, source_document_id, record_type, title, event_date, provider_name, summary_text, verification_status, source_origin, conflict_notes FROM health_records WHERE profile_id = ? ORDER BY event_date DESC, created_at DESC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(
                    HealthRecord(
                        c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4),
                        c.getString(5), c.getString(6), c.getString(7), c.getString(8), c.getString(9), c.getString(10)
                    )
                )
            }
        }
        return out
    }

    fun insertRecord(rec: HealthRecord, labs: List<LabMeasurement>, actorUserId: String) {
        val nowIso = Instant.now().toString()
        writableDatabase.insert("health_records", null, ContentValues().apply {
            put("id", rec.id); put("profile_id", rec.profileId); put("source_document_id", rec.sourceDocumentId)
            put("record_type", rec.recordType); put("title", rec.title); put("event_date", rec.eventDate)
            put("provider_name", rec.providerName); put("summary_text", rec.summaryText)
            put("verification_status", rec.verificationStatus); put("source_origin", rec.sourceOrigin)
            put("conflict_notes", rec.conflictNotes); put("created_at", nowIso)
        })
        for (l in labs) {
            writableDatabase.insert("lab_measurements", null, ContentValues().apply {
                put("id", l.id); put("record_id", rec.id); put("profile_id", rec.profileId)
                put("test_name", l.testName)
                if (l.valueNumeric != null) put("value_numeric", l.valueNumeric) else putNull("value_numeric")
                put("value_text", l.valueText); put("unit", l.unit); put("reference_range", l.referenceRange)
                put("measured_at", l.measuredAt); put("verification_status", l.verificationStatus)
            })
        }
        logAudit(actorUserId, rec.sourceOrigin, "record_created", "health_record", rec.id, rec.profileId)
    }

    fun updateVerificationStatus(recId: String, profileId: String, newStatus: String, actorUserId: String, actorRole: String, reason: String) {
        val oldStatus = readableDatabase.rawQuery("SELECT verification_status FROM health_records WHERE id = ?", arrayOf(recId)).use {
            if (it.moveToFirst()) it.getString(0) else return
        }
        val nowIso = Instant.now().toString()
        writableDatabase.insert("record_revisions", null, ContentValues().apply {
            put("id", UUID.randomUUID().toString()); put("record_id", recId)
            put("field_name", "verification_status"); put("previous_value", oldStatus)
            put("new_value", newStatus); put("edited_by_user_id", actorUserId)
            put("verification_status_after", newStatus); put("reason", reason); put("created_at", nowIso)
        })
        writableDatabase.update("health_records", ContentValues().apply {
            put("verification_status", newStatus); put("verified_by_user_id", actorUserId); put("verified_at", nowIso)
        }, "id = ? AND profile_id = ?", arrayOf(recId, profileId))
        writableDatabase.update("lab_measurements", ContentValues().apply { put("verification_status", newStatus) }, "record_id = ?", arrayOf(recId))
        logAudit(actorUserId, actorRole, "record_status_updated", "health_record", recId, profileId)
    }

    fun getLabMeasurements(profileId: String): List<LabMeasurement> {
        val out = mutableListOf<LabMeasurement>()
        readableDatabase.rawQuery(
            "SELECT id, record_id, profile_id, test_name, value_numeric, value_text, unit, reference_range, measured_at, verification_status FROM lab_measurements WHERE profile_id = ? ORDER BY measured_at ASC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(
                    LabMeasurement(
                        c.getString(0), c.getString(1), c.getString(2), c.getString(3),
                        if (c.isNull(4)) null else c.getDouble(4), c.getString(5), c.getString(6),
                        c.getString(7), c.getString(8), c.getString(9)
                    )
                )
            }
        }
        return out
    }

    // --- Reminders ---
    fun getReminders(profileId: String): List<ReminderItem> {
        val out = mutableListOf<ReminderItem>()
        readableDatabase.rawQuery(
            "SELECT id, profile_id, reminder_type, title, instructions, schedule_time, repeat_rule, status FROM reminders WHERE profile_id = ? ORDER BY schedule_time ASC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(ReminderItem(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4), c.getString(5), c.getString(6), c.getString(7)))
            }
        }
        return out
    }

    fun createReminder(profileId: String, type: String, title: String, instructions: String?, scheduleTime: String, repeatRule: String, actorUserId: String): ReminderItem {
        val id = UUID.randomUUID().toString()
        writableDatabase.insert("reminders", null, ContentValues().apply {
            put("id", id); put("profile_id", profileId); put("reminder_type", type)
            put("title", title.trim()); put("instructions", instructions)
            put("schedule_time", scheduleTime); put("repeat_rule", repeatRule); put("status", "active")
            put("created_at", Instant.now().toString())
        })
        logAudit(actorUserId, "patient", "reminder_created", "reminder", id, profileId)
        return ReminderItem(id, profileId, type, title.trim(), instructions, scheduleTime, repeatRule, "active")
    }

    fun logReminderAction(remId: String, profileId: String, action: String, actorUserId: String) {
        writableDatabase.insert("reminder_logs", null, ContentValues().apply {
            put("id", UUID.randomUUID().toString()); put("reminder_id", remId)
            put("action", action); put("action_at", Instant.now().toString())
            put("notes", "Self-reported on device")
        })
        if (action in listOf("completed", "skipped")) {
            writableDatabase.update("reminders", ContentValues().apply { put("status", action) }, "id = ? AND repeat_rule = 'once'", arrayOf(remId))
        }
        logAudit(actorUserId, "patient", "reminder_$action", "reminder", remId, profileId)
    }

    // --- Sharing & Clinician ---
    fun getClinicians(): List<UserAccount> {
        val out = mutableListOf<UserAccount>()
        readableDatabase.rawQuery("SELECT id, email, full_name, role, is_active, facility_name, specialty FROM users WHERE role = 'clinician' AND is_active = 1", null).use { c ->
            while (c.moveToNext()) {
                out.add(UserAccount(c.getString(0), c.getString(1), c.getString(2), c.getString(3), true, c.getString(5), c.getString(6)))
            }
        }
        return out
    }

    fun getSharesForProfile(profileId: String): List<ConsentShare> {
        val out = mutableListOf<ConsentShare>()
        readableDatabase.rawQuery(
            "SELECT cs.id, cs.profile_id, cs.clinician_user_id, u.full_name, cs.allowed_record_ids_json, cs.purpose, cs.expires_at, cs.revoked_at FROM consent_shares cs JOIN users u ON u.id = cs.clinician_user_id WHERE cs.profile_id = ? ORDER BY cs.created_at DESC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                out.add(ConsentShare(c.getString(0), c.getString(1), null, c.getString(2), c.getString(3), parseJsonList(c.getString(4)), c.getString(5), c.getString(6), c.getString(7)))
            }
        }
        return out
    }

    fun createShare(profileId: String, grantedByUserId: String, clinicianUserId: String, recordIds: List<String>, purpose: String, expiresHours: Long): ConsentShare {
        val id = UUID.randomUUID().toString()
        val now = Instant.now()
        val exp = now.plus(expiresHours, ChronoUnit.HOURS).toString()
        writableDatabase.insert("consent_shares", null, ContentValues().apply {
            put("id", id); put("profile_id", profileId); put("granted_by_user_id", grantedByUserId)
            put("clinician_user_id", clinicianUserId); put("allowed_record_ids_json", JSONArray(recordIds).toString())
            put("purpose", purpose); put("expires_at", exp); put("created_at", now.toString())
        })
        logAudit(grantedByUserId, "patient", "consent_share_granted", "consent_share", id, profileId)
        return ConsentShare(id, profileId, null, clinicianUserId, null, recordIds, purpose, exp, null)
    }

    fun revokeShare(shareId: String, profileId: String, actorUserId: String) {
        writableDatabase.update("consent_shares", ContentValues().apply { put("revoked_at", Instant.now().toString()) }, "id = ? AND profile_id = ?", arrayOf(shareId, profileId))
        logAudit(actorUserId, "patient", "consent_share_revoked", "consent_share", shareId, profileId)
    }

    fun getActiveSharesForClinician(clinicianUserId: String): List<ConsentShare> {
        val out = mutableListOf<ConsentShare>()
        val now = Instant.now()
        readableDatabase.rawQuery(
            "SELECT cs.id, cs.profile_id, pp.full_name, cs.clinician_user_id, cs.allowed_record_ids_json, cs.purpose, cs.expires_at, cs.revoked_at FROM consent_shares cs JOIN patient_profiles pp ON pp.id = cs.profile_id WHERE cs.clinician_user_id = ? AND cs.revoked_at IS NULL ORDER BY cs.created_at DESC",
            arrayOf(clinicianUserId)
        ).use { c ->
            while (c.moveToNext()) {
                val exp = Instant.parse(c.getString(6))
                if (exp.isAfter(now)) {
                    out.add(ConsentShare(c.getString(0), c.getString(1), c.getString(2), c.getString(3), null, parseJsonList(c.getString(4)), c.getString(5), c.getString(6), null))
                }
            }
        }
        return out
    }

    fun getClinicianNotes(profileId: String): List<ClinicianNote> {
        val out = mutableListOf<ClinicianNote>()
        readableDatabase.rawQuery("SELECT id, profile_id, clinician_user_id, note_text, follow_up_date, created_at FROM clinician_notes WHERE profile_id = ? ORDER BY created_at DESC", arrayOf(profileId)).use { c ->
            while (c.moveToNext()) {
                out.add(ClinicianNote(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4), c.getString(5)))
            }
        }
        return out
    }

    fun addClinicianNote(profileId: String, clinicianUserId: String, shareId: String, text: String, followUpDate: String?) {
        val id = UUID.randomUUID().toString()
        writableDatabase.insert("clinician_notes", null, ContentValues().apply {
            put("id", id); put("profile_id", profileId); put("clinician_user_id", clinicianUserId)
            put("consent_share_id", shareId); put("note_text", text); put("follow_up_date", followUpDate)
            put("created_at", Instant.now().toString())
        })
        logAudit(clinicianUserId, "clinician", "clinician_note_added", "clinician_note", id, profileId)
    }

    // --- AI Conversations ---
    fun getAiHistory(profileId: String): List<AIConversationItem> {
        val out = mutableListOf<AIConversationItem>()
        readableDatabase.rawQuery("SELECT id, profile_id, mode, user_message, assistant_response, cited_record_ids_json, ai_model_used, ai_available, created_at FROM ai_conversations WHERE profile_id = ? ORDER BY created_at ASC", arrayOf(profileId)).use { c ->
            while (c.moveToNext()) {
                out.add(AIConversationItem(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4), parseJsonList(c.getString(5)), c.getString(6), c.getInt(7) == 1, c.getString(8)))
            }
        }
        return out
    }

    fun saveAiTurn(profileId: String, mode: String, userMsg: String, ans: String, citedIds: List<String>, modelUsed: String?, aiAvailable: Boolean) {
        writableDatabase.insert("ai_conversations", null, ContentValues().apply {
            put("id", UUID.randomUUID().toString()); put("profile_id", profileId); put("mode", mode)
            put("user_message", userMsg); put("assistant_response", ans)
            put("cited_record_ids_json", JSONArray(citedIds).toString())
            put("ai_model_used", modelUsed); put("ai_available", if (aiAvailable) 1 else 0)
            put("created_at", Instant.now().toString())
        })
    }

    fun clearAiHistory(profileId: String, actorUserId: String) {
        writableDatabase.delete("ai_conversations", "profile_id = ?", arrayOf(profileId))
        logAudit(actorUserId, "patient", "ai_history_cleared", "ai_conversation", profileId = profileId)
    }

    // --- Admin ---
    fun getAllUsers(): List<UserAccount> {
        val out = mutableListOf<UserAccount>()
        readableDatabase.rawQuery("SELECT id, email, full_name, role, is_active, facility_name, specialty FROM users ORDER BY created_at DESC", null).use { c ->
            while (c.moveToNext()) {
                out.add(UserAccount(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getInt(4) == 1, c.getString(5), c.getString(6)))
            }
        }
        return out
    }

    fun setUserActive(targetUserId: String, active: Boolean, adminId: String) {
        writableDatabase.update("users", ContentValues().apply { put("is_active", if (active) 1 else 0) }, "id = ?", arrayOf(targetUserId))
        logAudit(adminId, "admin", "admin_toggled_user", "user", targetUserId)
    }

    fun getSetting(key: String, default: String): String {
        readableDatabase.rawQuery("SELECT value FROM system_settings WHERE key = ?", arrayOf(key)).use { c ->
            return if (c.moveToFirst()) c.getString(0) else default
        }
    }

    fun setSetting(key: String, value: String) {
        writableDatabase.insertWithOnConflict("system_settings", null, ContentValues().apply {
            put("key", key); put("value", value)
        }, SQLiteDatabase.CONFLICT_REPLACE)
    }
}
