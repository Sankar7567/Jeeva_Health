package com.jeevacare.app.network

import android.content.Context
import com.jeevacare.app.data.AICitation
import com.jeevacare.app.data.AIResponse
import com.jeevacare.app.data.HealthRecord
import com.jeevacare.app.data.PatientProfile
import com.jeevacare.app.data.ReminderItem
import org.json.JSONArray
import org.json.JSONObject
import java.io.DataOutputStream
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID

object UrlNormalizer {
    fun normalizeBaseUrl(raw: String): String {
        val trimmed = raw.trim().trimEnd('/')
        if (trimmed.isEmpty()) return "http://10.0.2.2:8000/api/v1"
        val withScheme = if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) trimmed else "http://$trimmed"
        return if (withScheme.endsWith("/api/v1")) withScheme else "$withScheme/api/v1"
    }
}

class ApiClient(context: Context) {
    private val prefs = context.getSharedPreferences("jeevacare_prefs", Context.MODE_PRIVATE)

    var baseUrl: String
        get() = prefs.getString("server_url", "http://10.0.2.2:8000/api/v1") ?: "http://10.0.2.2:8000/api/v1"
        set(value) = prefs.edit().putString("server_url", UrlNormalizer.normalizeBaseUrl(value)).apply()

    var authToken: String?
        get() = prefs.getString("auth_token", null)
        set(value) = prefs.edit().putString("auth_token", value).apply()

    var userEmail: String?
        get() = prefs.getString("user_email", null)
        set(value) = prefs.edit().putString("user_email", value).apply()

    private fun request(method: String, path: String, jsonBody: JSONObject? = null): Pair<Int, String> {
        val conn = (URL("$baseUrl$path").openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 6000
            readTimeout = 15000
            setRequestProperty("Accept", "application/json")
            authToken?.let { setRequestProperty("Authorization", "Bearer $it") }
            if (jsonBody != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
        }
        if (jsonBody != null) {
            conn.outputStream.use { it.write(jsonBody.toString().toByteArray(Charsets.UTF_8)) }
        }
        val code = conn.responseCode
        val stream = if (code in 200..299) conn.inputStream else conn.errorStream
        val text = stream?.bufferedReader()?.readText() ?: ""
        conn.disconnect()
        return code to text
    }

    fun checkHealth(): Boolean = try {
        val (code, _) = request("GET", "/health")
        code == 200
    } catch (_: Exception) {
        false
    }

    fun login(email: String, password: String): Result<String> = runCatching {
        val (code, body) = request("POST", "/auth/login", JSONObject().put("email", email).put("password", password))
        if (code !in 200..299) error("Login failed ($code): $body")
        val obj = JSONObject(body)
        val token = obj.getString("access_token")
        authToken = token
        userEmail = email
        token
    }

    fun register(fullName: String, email: String, password: String): Result<String> = runCatching {
        val payload = JSONObject()
            .put("full_name", fullName)
            .put("email", email)
            .put("password", password)
            .put("preferred_language", "en")
        val (code, body) = request("POST", "/auth/register", payload)
        if (code !in 200..299) error("Registration failed ($code): $body")
        val obj = JSONObject(body)
        val token = obj.getString("access_token")
        authToken = token
        userEmail = email
        obj.optString("recovery_code", "")
    }

    fun fetchProfiles(): List<PatientProfile> {
        val (code, body) = request("GET", "/profiles")
        if (code !in 200..299) error("HTTP $code")
        val arr = JSONArray(body)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            PatientProfile(
                id = o.getString("id"),
                fullName = o.getString("full_name"),
                relationshipType = o.getString("relationship_type"),
                bloodGroup = if (o.isNull("blood_group")) null else o.optString("blood_group"),
                isDemoData = o.optBoolean("is_demo_data", false)
            )
        }
    }

    fun createProfile(fullName: String, relationship: String, bloodGroup: String?): PatientProfile {
        val payload = JSONObject()
            .put("full_name", fullName)
            .put("relationship_type", relationship)
            .put("blood_group", bloodGroup)
        val (code, body) = request("POST", "/profiles", payload)
        if (code !in 200..299) error("HTTP $code: $body")
        val o = JSONObject(body)
        return PatientProfile(
            id = o.getString("id"),
            fullName = o.getString("full_name"),
            relationshipType = o.getString("relationship_type"),
            bloodGroup = if (o.isNull("blood_group")) null else o.optString("blood_group"),
            isDemoData = o.optBoolean("is_demo_data", false)
        )
    }

    fun fetchRecords(profileId: String): List<HealthRecord> {
        val (code, body) = request("GET", "/profiles/$profileId/records")
        if (code !in 200..299) error("HTTP $code")
        val arr = JSONArray(body)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            HealthRecord(
                id = o.getString("id"),
                profileId = o.getString("profile_id"),
                recordType = o.getString("record_type"),
                title = o.getString("title"),
                eventDate = o.getString("event_date"),
                providerName = if (o.isNull("provider_name")) null else o.optString("provider_name"),
                summaryText = o.optString("summary_text", ""),
                verificationStatus = o.getString("verification_status"),
                sourceOrigin = o.getString("source_origin")
            )
        }
    }

    fun confirmRecord(recordId: String) {
        val (code, body) = request("POST", "/records/$recordId/confirm", JSONObject())
        if (code !in 200..299) error("HTTP $code: $body")
    }

    fun createManualRecord(profileId: String, type: String, title: String, eventDate: String, summary: String) {
        val payload = JSONObject()
            .put("record_type", type)
            .put("title", title)
            .put("event_date", eventDate)
            .put("summary_text", summary)
        val (code, body) = request("POST", "/profiles/$profileId/records", payload)
        if (code !in 200..299) error("HTTP $code: $body")
    }

    fun fetchReminders(profileId: String): List<ReminderItem> {
        val (code, body) = request("GET", "/profiles/$profileId/reminders")
        if (code !in 200..299) error("HTTP $code")
        val arr = JSONArray(body)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            ReminderItem(
                id = o.getString("id"),
                profileId = o.getString("profile_id"),
                reminderType = o.getString("reminder_type"),
                title = o.getString("title"),
                instructions = if (o.isNull("instructions")) null else o.optString("instructions"),
                scheduleTime = o.getString("schedule_time"),
                repeatRule = o.getString("repeat_rule"),
                status = o.getString("status")
            )
        }
    }

    fun logReminder(reminderId: String, action: String) {
        val (code, body) = request("POST", "/reminders/$reminderId/log", JSONObject().put("action", action))
        if (code !in 200..299) error("HTTP $code: $body")
    }

    fun askCompanion(profileId: String, question: String, mode: String, language: String): AIResponse {
        val payload = JSONObject()
            .put("question", question)
            .put("mode", mode)
            .put("language", language)
        val (code, body) = request("POST", "/profiles/$profileId/ai/ask", payload)
        if (code !in 200..299) error("HTTP $code: $body")
        val obj = JSONObject(body)
        val citesArr = obj.optJSONArray("citations") ?: JSONArray()
        val cites = (0 until citesArr.length()).map { idx ->
            val c = citesArr.getJSONObject(idx)
            AICitation(
                recordId = c.getString("record_id"),
                title = c.getString("title"),
                eventDate = c.getString("event_date"),
                verificationStatus = c.getString("verification_status")
            )
        }
        return AIResponse(
            answer = obj.getString("answer"),
            aiAvailable = obj.optBoolean("ai_available", false),
            aiModelUsed = if (obj.isNull("ai_model_used")) null else obj.optString("ai_model_used"),
            citations = cites
        )
    }

    fun uploadDocument(
        profileId: String,
        file: File,
        originalFilename: String,
        mimeType: String,
        category: String,
        clientUploadId: String
    ) {
        val boundary = "JeevaCare-${UUID.randomUUID()}"
        val conn = (URL("$baseUrl/profiles/$profileId/documents").openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            doOutput = true
            connectTimeout = 8000
            readTimeout = 30000
            authToken?.let { setRequestProperty("Authorization", "Bearer $it") }
            setRequestProperty("Idempotency-Key", clientUploadId)
            setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
        }
        DataOutputStream(conn.outputStream).use { out ->
            out.writeBytes("--$boundary\r\n")
            out.writeBytes("Content-Disposition: form-data; name=\"category\"\r\n\r\n$category\r\n")
            out.writeBytes("--$boundary\r\n")
            out.writeBytes("Content-Disposition: form-data; name=\"file\"; filename=\"$originalFilename\"\r\n")
            out.writeBytes("Content-Type: $mimeType\r\n\r\n")
            file.inputStream().use { it.copyTo(out) }
            out.writeBytes("\r\n--$boundary--\r\n")
            out.flush()
        }
        val code = conn.responseCode
        val errText = if (code !in 200..299) conn.errorStream?.bufferedReader()?.readText() else null
        conn.disconnect()
        if (code !in 200..299) error("Upload failed ($code): $errText")
    }
}
