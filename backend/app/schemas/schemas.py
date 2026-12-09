from datetime import date, datetime
from typing import Annotated, Any, Literal
from pydantic import BaseModel, Field

EmailString = Annotated[str, Field(min_length=3, max_length=255, pattern=r"^[^@\s]+@[^@\s]+$")]


# --- Auth ---
class RegisterRequest(BaseModel):
    email: EmailString
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    preferred_language: Literal["en", "te"] = "en"


class LoginRequest(BaseModel):
    email: EmailString
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ResetPasswordRequest(BaseModel):
    email: EmailString
    recovery_code: str
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    preferred_language: str
    facility_name: str | None = None
    specialty: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserOut
    recovery_code: str | None = None


# --- Profiles ---
class ProfileCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    date_of_birth: date | None = None
    relationship_type: Literal["self", "spouse", "child", "parent", "other"] = "self"
    gender: str | None = Field(default=None, max_length=32)
    contact_phone: str | None = Field(default=None, max_length=40)
    emergency_contact: str | None = Field(default=None, max_length=200)
    blood_group: str | None = Field(default=None, max_length=16)
    allergies: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    surgeries: list[str] = Field(default_factory=list)
    hospitalisations: list[str] = Field(default_factory=list)
    notes: str | None = None
    is_demo_data: bool = False


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    date_of_birth: date | None = None
    relationship_type: Literal["self", "spouse", "child", "parent", "other"] | None = None
    gender: str | None = None
    contact_phone: str | None = None
    emergency_contact: str | None = None
    blood_group: str | None = None
    allergies: list[str] | None = None
    conditions: list[str] | None = None
    surgeries: list[str] | None = None
    hospitalisations: list[str] | None = None
    notes: str | None = None


class ProfileOut(BaseModel):
    id: str
    account_user_id: str
    full_name: str
    date_of_birth: date | None
    age_years: int | None
    relationship_type: str
    gender: str | None
    contact_phone: str | None
    emergency_contact: str | None
    blood_group: str | None
    allergies: list[str]
    conditions: list[str]
    surgeries: list[str]
    hospitalisations: list[str]
    notes: str | None
    is_demo_data: bool
    created_at: datetime


# --- Documents ---
DOCUMENT_CATEGORIES = Literal[
    "prescription",
    "lab_report",
    "discharge_summary",
    "consultation_note",
    "imaging_report",
    "vaccination_record",
    "referral_letter",
    "medical_certificate",
    "other",
]


class DocumentOut(BaseModel):
    id: str
    profile_id: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    category: str
    document_date: date | None
    provider_name: str | None
    ocr_status: str
    ocr_text: str | None
    extraction: dict[str, Any] | None
    extraction_confidence: float | None
    duplicate_of_document_id: str | None
    created_at: datetime


# --- Health Records ---
RECORD_TYPES = Literal[
    "consultation",
    "prescription",
    "lab_test",
    "diagnosis",
    "hospitalisation",
    "procedure",
    "referral",
    "vaccination",
    "medication",
    "follow_up",
    "observation",
]

VERIFICATION_STATUSES = Literal[
    "patient_entered",
    "ai_extracted",
    "patient_confirmed",
    "clinician_verified",
    "unverified",
    "conflicting",
    "historical",
]


class LabMeasurementIn(BaseModel):
    test_name: str
    value_numeric: float | None = None
    value_text: str
    unit: str | None = None
    reference_range: str | None = None


class HealthRecordCreate(BaseModel):
    source_document_id: str | None = None
    record_type: RECORD_TYPES
    title: str = Field(min_length=1, max_length=255)
    event_date: date
    provider_name: str | None = None
    summary_text: str = ""
    structured_data: dict[str, Any] = Field(default_factory=dict)
    verification_status: VERIFICATION_STATUSES = "patient_entered"
    source_origin: Literal["patient", "clinician", "ai"] = "patient"
    lab_measurements: list[LabMeasurementIn] = Field(default_factory=list)


class HealthRecordUpdate(BaseModel):
    title: str | None = None
    event_date: date | None = None
    provider_name: str | None = None
    summary_text: str | None = None
    structured_data: dict[str, Any] | None = None
    reason: str | None = None


class HealthRecordOut(BaseModel):
    id: str
    profile_id: str
    source_document_id: str | None
    record_type: str
    title: str
    event_date: date
    provider_name: str | None
    summary_text: str
    structured_data: dict[str, Any]
    verification_status: str
    source_origin: str
    conflict_notes: str | None
    verified_by_user_id: str | None
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RevisionOut(BaseModel):
    id: str
    record_id: str
    field_name: str
    previous_value: str | None
    new_value: str | None
    edited_by_user_id: str | None
    verification_status_after: str
    reason: str | None
    created_at: datetime


# --- Reminders ---
class ReminderCreate(BaseModel):
    source_record_id: str | None = None
    reminder_type: Literal["medication", "appointment", "investigation", "follow_up", "vaccination", "lifestyle", "custom"]
    title: str = Field(min_length=1, max_length=200)
    instructions: str | None = None
    schedule_time: datetime
    repeat_rule: Literal["once", "daily", "weekly", "custom"] = "once"
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None


class ReminderUpdate(BaseModel):
    title: str | None = None
    instructions: str | None = None
    schedule_time: datetime | None = None
    repeat_rule: Literal["once", "daily", "weekly", "custom"] | None = None
    status: Literal["active", "completed", "skipped", "paused"] | None = None


class ReminderLogCreate(BaseModel):
    action: Literal["completed", "skipped", "rescheduled", "missed"]
    notes: str | None = None


class ReminderOut(BaseModel):
    id: str
    profile_id: str
    source_record_id: str | None
    reminder_type: str
    title: str
    instructions: str | None
    schedule_time: datetime
    repeat_rule: str
    quiet_hours_start: str | None
    quiet_hours_end: str | None
    status: str
    created_at: datetime


# --- AI Companion ---
class AIAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    mode: Literal["record_qa", "general_education"] = "record_qa"
    language: Literal["en", "te"] = "en"


class AICitation(BaseModel):
    record_id: str
    title: str
    event_date: date
    verification_status: str
    source_document_id: str | None


class AIAskResponse(BaseModel):
    conversation_id: str
    mode: str
    answer: str
    citations: list[AICitation]
    ai_available: bool
    ai_model_used: str | None
    safety_notice: str | None = None


# --- Sharing & Clinician ---
class ShareCreate(BaseModel):
    clinician_user_id: str
    allowed_record_ids: list[str] = Field(min_length=1)
    purpose: str = Field(default="Clinical consultation", max_length=255)
    expires_in_hours: int = Field(default=48, ge=1, le=720)


class ShareOut(BaseModel):
    id: str
    profile_id: str
    clinician_user_id: str
    clinician_name: str | None = None
    allowed_record_ids: list[str]
    purpose: str
    expires_at: datetime
    revoked_at: datetime | None
    created_at: datetime


class ClinicianVerifyRequest(BaseModel):
    verification_status: Literal["clinician_verified", "conflicting"]
    corrected_summary: str | None = None
    corrected_title: str | None = None
    reason: str | None = None


class ClinicianNoteCreate(BaseModel):
    note_text: str = Field(min_length=1, max_length=4000)
    follow_up_date: date | None = None


# --- Admin ---
class AdminUserUpdate(BaseModel):
    role: Literal["patient", "clinician", "admin"] | None = None
    is_active: bool | None = None
    facility_name: str | None = None
    specialty: str | None = None


class SystemSettingsUpdate(BaseModel):
    ai_enabled: bool | None = None
    ollama_model: str | None = None
