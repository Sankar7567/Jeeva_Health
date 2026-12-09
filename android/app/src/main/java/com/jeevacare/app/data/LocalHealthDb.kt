package com.jeevacare.app.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

class LocalHealthDb(context: Context) : SQLiteOpenHelper(context, "jeevacare_local.db", null, 1) {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("""
            CREATE TABLE cached_profiles (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                relationship_type TEXT NOT NULL,
                blood_group TEXT,
                is_demo_data INTEGER NOT NULL DEFAULT 0
            )
        """)
        db.execSQL("""
            CREATE TABLE cached_records (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL,
                record_type TEXT NOT NULL,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                provider_name TEXT,
                summary_text TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                source_origin TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE cached_reminders (
                id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL,
                reminder_type TEXT NOT NULL,
                title TEXT NOT NULL,
                instructions TEXT,
                schedule_time TEXT NOT NULL,
                repeat_rule TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)
        db.execSQL("""
            CREATE TABLE pending_uploads (
                client_upload_id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL,
                file_path TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                last_error TEXT,
                created_at INTEGER NOT NULL
            )
        """)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {}

    fun replaceProfiles(items: List<PatientProfile>) {
        writableDatabase.apply {
            beginTransaction()
            try {
                delete("cached_profiles", null, null)
                for (p in items) {
                    val cv = ContentValues().apply {
                        put("id", p.id)
                        put("full_name", p.fullName)
                        put("relationship_type", p.relationshipType)
                        put("blood_group", p.bloodGroup)
                        put("is_demo_data", if (p.isDemoData) 1 else 0)
                    }
                    insert("cached_profiles", null, cv)
                }
                setTransactionSuccessful()
            } finally {
                endTransaction()
            }
        }
    }

    fun getProfiles(): List<PatientProfile> {
        val list = mutableListOf<PatientProfile>()
        readableDatabase.rawQuery("SELECT * FROM cached_profiles", null).use { c ->
            while (c.moveToNext()) {
                list.add(
                    PatientProfile(
                        id = c.getString(0),
                        fullName = c.getString(1),
                        relationshipType = c.getString(2),
                        bloodGroup = c.getString(3),
                        isDemoData = c.getInt(4) == 1
                    )
                )
            }
        }
        return list
    }

    fun replaceRecords(profileId: String, items: List<HealthRecord>) {
        writableDatabase.apply {
            beginTransaction()
            try {
                delete("cached_records", "profile_id = ?", arrayOf(profileId))
                for (r in items) {
                    val cv = ContentValues().apply {
                        put("id", r.id)
                        put("profile_id", r.profileId)
                        put("record_type", r.recordType)
                        put("title", r.title)
                        put("event_date", r.eventDate)
                        put("provider_name", r.providerName)
                        put("summary_text", r.summaryText)
                        put("verification_status", r.verificationStatus)
                        put("source_origin", r.sourceOrigin)
                    }
                    insert("cached_records", null, cv)
                }
                setTransactionSuccessful()
            } finally {
                endTransaction()
            }
        }
    }

    fun getRecords(profileId: String): List<HealthRecord> {
        val list = mutableListOf<HealthRecord>()
        readableDatabase.rawQuery(
            "SELECT * FROM cached_records WHERE profile_id = ? ORDER BY event_date DESC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    HealthRecord(
                        id = c.getString(0),
                        profileId = c.getString(1),
                        recordType = c.getString(2),
                        title = c.getString(3),
                        eventDate = c.getString(4),
                        providerName = c.getString(5),
                        summaryText = c.getString(6),
                        verificationStatus = c.getString(7),
                        sourceOrigin = c.getString(8)
                    )
                )
            }
        }
        return list
    }

    fun replaceReminders(profileId: String, items: List<ReminderItem>) {
        writableDatabase.apply {
            beginTransaction()
            try {
                delete("cached_reminders", "profile_id = ?", arrayOf(profileId))
                for (r in items) {
                    val cv = ContentValues().apply {
                        put("id", r.id)
                        put("profile_id", r.profileId)
                        put("reminder_type", r.reminderType)
                        put("title", r.title)
                        put("instructions", r.instructions)
                        put("schedule_time", r.scheduleTime)
                        put("repeat_rule", r.repeatRule)
                        put("status", r.status)
                    }
                    insert("cached_reminders", null, cv)
                }
                setTransactionSuccessful()
            } finally {
                endTransaction()
            }
        }
    }

    fun getReminders(profileId: String): List<ReminderItem> {
        val list = mutableListOf<ReminderItem>()
        readableDatabase.rawQuery(
            "SELECT * FROM cached_reminders WHERE profile_id = ? ORDER BY schedule_time ASC",
            arrayOf(profileId)
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    ReminderItem(
                        id = c.getString(0),
                        profileId = c.getString(1),
                        reminderType = c.getString(2),
                        title = c.getString(3),
                        instructions = c.getString(4),
                        scheduleTime = c.getString(5),
                        repeatRule = c.getString(6),
                        status = c.getString(7)
                    )
                )
            }
        }
        return list
    }

    fun enqueueUpload(item: PendingUpload) {
        val cv = ContentValues().apply {
            put("client_upload_id", item.clientUploadId)
            put("profile_id", item.profileId)
            put("file_path", item.filePath)
            put("original_filename", item.originalFilename)
            put("mime_type", item.mimeType)
            put("category", item.category)
            put("status", item.status)
            put("last_error", item.lastError)
            put("created_at", item.createdAt)
        }
        writableDatabase.insertWithOnConflict("pending_uploads", null, cv, SQLiteDatabase.CONFLICT_REPLACE)
    }

    fun getPendingUploads(profileId: String? = null): List<PendingUpload> {
        val list = mutableListOf<PendingUpload>()
        val sql = if (profileId != null) {
            "SELECT * FROM pending_uploads WHERE profile_id = ? AND status != 'synced' ORDER BY created_at DESC"
        } else {
            "SELECT * FROM pending_uploads WHERE status != 'synced' ORDER BY created_at ASC"
        }
        val args = if (profileId != null) arrayOf(profileId) else null
        readableDatabase.rawQuery(sql, args).use { c ->
            while (c.moveToNext()) {
                list.add(
                    PendingUpload(
                        clientUploadId = c.getString(0),
                        profileId = c.getString(1),
                        filePath = c.getString(2),
                        originalFilename = c.getString(3),
                        mimeType = c.getString(4),
                        category = c.getString(5),
                        status = c.getString(6),
                        lastError = c.getString(7),
                        createdAt = c.getLong(8)
                    )
                )
            }
        }
        return list
    }

    fun updateUploadStatus(clientUploadId: String, status: String, error: String?) {
        val cv = ContentValues().apply {
            put("status", status)
            put("last_error", error)
        }
        writableDatabase.update("pending_uploads", cv, "client_upload_id = ?", arrayOf(clientUploadId))
    }

    fun clearAll() {
        writableDatabase.apply {
            delete("cached_profiles", null, null)
            delete("cached_records", null, null)
            delete("cached_reminders", null, null)
            delete("pending_uploads", null, null)
        }
    }
}
