package com.jeevacare.app.data

data class UserAccount(
    val id: String,
    val email: String,
    val fullName: String,
    val role: String, // patient | clinician | admin
    val isActive: Boolean,
    val facilityName: String? = null,
    val specialty: String? = null
)

data class PatientProfile(
    val id: String,
    val accountUserId: String,
    val fullName: String,
    val dateOfBirth: String?,
    val relationshipType: String,
    val bloodGroup: String?,
    val allergies: List<String> = emptyList(),
    val conditions: List<String> = emptyList(),
    val emergencyContact: String? = null,
    val isDemoData: Boolean = false
)

data class StoredDocument(
    val id: String,
    val profileId: String,
    val originalFilename: String,
    val storedPath: String,
    val mimeType: String,
    val fileSizeBytes: Long,
    val sha256Hash: String,
    val category: String,
    val documentDate: String?,
    val providerName: String?,
    val ocrStatus: String,
    val ocrText: String?,
    val extractionConfidence: Double,
    val duplicateOfDocumentId: String?,
    val createdAt: String
)

data class HealthRecord(
    val id: String,
    val profileId: String,
    val sourceDocumentId: String? = null,
    val recordType: String,
    val title: String,
    val eventDate: String,
    val providerName: String? = null,
    val summaryText: String,
    val verificationStatus: String,
    val sourceOrigin: String,
    val conflictNotes: String? = null
)

data class RecordRevision(
    val id: String,
    val recordId: String,
    val fieldName: String,
    val previousValue: String?,
    val newValue: String?,
    val verificationStatusAfter: String,
    val reason: String?,
    val createdAt: String
)

data class LabMeasurement(
    val id: String,
    val recordId: String,
    val profileId: String,
    val testName: String,
    val valueNumeric: Double?,
    val valueText: String,
    val unit: String?,
    val referenceRange: String?,
    val measuredAt: String,
    val verificationStatus: String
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

data class ConsentShare(
    val id: String,
    val profileId: String,
    val patientName: String? = null,
    val clinicianUserId: String,
    val clinicianName: String? = null,
    val allowedRecordIds: List<String>,
    val purpose: String,
    val expiresAt: String,
    val revokedAt: String?
)

data class ClinicianNote(
    val id: String,
    val profileId: String,
    val clinicianUserId: String?,
    val noteText: String,
    val followUpDate: String?,
    val createdAt: String
)

data class AICitation(
    val recordId: String,
    val title: String,
    val eventDate: String,
    val verificationStatus: String
)

data class AIConversationItem(
    val id: String,
    val profileId: String,
    val mode: String,
    val userMessage: String,
    val assistantResponse: String,
    val citedRecordIds: List<String>,
    val aiModelUsed: String?,
    val aiAvailable: Boolean,
    val createdAt: String
)

data class AIResponse(
    val answer: String,
    val aiAvailable: Boolean,
    val aiModelUsed: String?,
    val citations: List<AICitation>
)

data class AuditLogItem(
    val id: String,
    val actorRole: String,
    val action: String,
    val resourceType: String,
    val outcome: String,
    val createdAt: String
)

data class LocalModelInfo(
    val filename: String?,
    val sha256: String?,
    val sizeMb: Double,
    val loaded: Boolean,
    val aiEnabled: Boolean,
    val runtimeAvailable: Boolean,
    val statusMessage: String
)
