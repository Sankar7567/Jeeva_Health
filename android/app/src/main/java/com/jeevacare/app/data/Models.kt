package com.jeevacare.app.data

data class PatientProfile(
    val id: String,
    val fullName: String,
    val relationshipType: String,
    val bloodGroup: String?,
    val isDemoData: Boolean
)

data class HealthRecord(
    val id: String,
    val profileId: String,
    val recordType: String,
    val title: String,
    val eventDate: String,
    val providerName: String?,
    val summaryText: String,
    val verificationStatus: String,
    val sourceOrigin: String
)

data class ReminderItem(
    val id: String,
    val profileId: String,
    val reminderType: String,
    val title: String,
    val instructions: String?,
    val scheduleTime: String,
    val repeatRule: String,
    val status: String
)

data class PendingUpload(
    val clientUploadId: String,
    val profileId: String,
    val filePath: String,
    val originalFilename: String,
    val mimeType: String,
    val category: String,
    val status: String, // queued | uploading | failed | synced
    val lastError: String?,
    val createdAt: Long
)

data class AICitation(
    val recordId: String,
    val title: String,
    val eventDate: String,
    val verificationStatus: String
)

data class AIResponse(
    val answer: String,
    val aiAvailable: Boolean,
    val aiModelUsed: String?,
    val citations: List<AICitation>
)
