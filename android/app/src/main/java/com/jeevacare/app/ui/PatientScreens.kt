package com.jeevacare.app.ui

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.jeevacare.app.ai.LocalAiEngine
import com.jeevacare.app.ai.LocalModelManager
import com.jeevacare.app.data.*
import com.jeevacare.app.domain.BackupService
import com.jeevacare.app.domain.LocalDocIntelligence
import com.jeevacare.app.domain.LocalPdfExporter
import com.jeevacare.app.security.SecurityUtils
import com.jeevacare.app.sync.ReminderNotificationWorker
import java.io.File
import java.time.Instant
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import java.util.UUID

private fun resolveFilename(context: Context, uri: Uri): String {
    context.contentResolver.query(uri, null, null, null, null)?.use { c ->
        val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
        if (idx >= 0 && c.moveToFirst()) return c.getString(idx)
    }
    return "doc_${System.currentTimeMillis()}.bin"
}

@Composable
fun PatientPortalScreen(
    user: UserAccount,
    db: LocalHealthDb,
    darkTheme: Boolean,
    onToggleTheme: () -> Unit,
    onLogout: () -> Unit
) {
    val context = LocalContext.current
    var profiles by remember { mutableStateOf(db.getProfiles(user.id)) }
    var activeProfile by remember { mutableStateOf(profiles.firstOrNull()) }
    var selectedTab by remember { mutableIntStateOf(0) }
    var notice by remember { mutableStateOf<String?>(null) }
    var refreshTick by remember { mutableIntStateOf(0) }

    fun refresh() {
        profiles = db.getProfiles(user.id)
        activeProfile = profiles.find { it.id == activeProfile?.id } ?: profiles.firstOrNull()
        refreshTick++
    }

    val tabs = listOf("Home", "Docs", "Timeline", "Insights", "AI", "Remind", "Share")

    Scaffold(
        topBar = {
            @OptIn(ExperimentalMaterial3Api::class)
            TopAppBar(
                title = { Text("JeevaCare • Standalone") },
                actions = {
                    TextButton(onClick = onToggleTheme) { Text(if (darkTheme) "Light" else "Dark") }
                    TextButton(onClick = onLogout) { Text("Logout") }
                }
            )
        },
        bottomBar = {
            NavigationBar {
                tabs.forEachIndexed { idx, label ->
                    NavigationBarItem(
                        selected = selectedTab == idx,
                        onClick = { selectedTab = idx },
                        icon = { Text("${idx + 1}") },
                        label = { Text(label, maxLines = 1) }
                    )
                }
            }
        }
    ) { padding ->
        Column(modifier = Modifier.padding(padding).padding(12.dp)) {
            // Active Family Profile Switcher Banner
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(10.dp)) {
                    Text(
                        "Standalone On-Device Mode (No Internet / Laptop Required)",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.primary
                    )
                    if (activeProfile != null) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                "Profile: ${activeProfile!!.fullName} (${activeProfile!!.relationshipType})",
                                modifier = Modifier.weight(1f),
                                fontWeight = FontWeight.Bold
                            )
                            if (profiles.size > 1) {
                                TextButton(onClick = {
                                    val nextIdx = (profiles.indexOfFirst { it.id == activeProfile?.id } + 1) % profiles.size
                                    activeProfile = profiles[nextIdx]
                                    refreshTick++
                                }) { Text("Switch") }
                            }
                        }
                    } else {
                        Text("No patient profile yet. Create one below.", fontWeight = FontWeight.SemiBold)
                    }
                    notice?.let {
                        Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.secondary)
                    }
                }
            }
            Spacer(Modifier.height(8.dp))

            val profile = activeProfile
            when (selectedTab) {
                0 -> HomeAndProfilesTab(
                    user = user,
                    db = db,
                    profiles = profiles,
                    activeProfile = profile,
                    refreshTick = refreshTick,
                    onProfileSelected = { activeProfile = it; refreshTick++ },
                    onCreated = {
                        refresh()
                        activeProfile = it
                        notice = "Created profile '${it.fullName}'"
                    }
                )
                1 -> if (profile != null) DocumentsTab(context, db, user, profile, refreshTick) { msg ->
                    notice = msg
                    refreshTick++
                }
                2 -> if (profile != null) TimelineTab(db, user, profile, refreshTick) { msg ->
                    notice = msg
                    refreshTick++
                }
                3 -> if (profile != null) InsightsTab(db, profile, refreshTick)
                4 -> if (profile != null) AiCompanionTab(context, db, user, profile, refreshTick) { msg ->
                    notice = msg
                    refreshTick++
                }
                5 -> if (profile != null) RemindersTab(context, db, user, profile, refreshTick) { msg ->
                    notice = msg
                    refreshTick++
                }
                6 -> if (profile != null) ShareAndBackupTab(context, db, user, profile, refreshTick) { msg ->
                    notice = msg
                    refresh()
                }
            }
        }
    }
}

@Composable
private fun HomeAndProfilesTab(
    user: UserAccount,
    db: LocalHealthDb,
    profiles: List<PatientProfile>,
    activeProfile: PatientProfile?,
    refreshTick: Int,
    onProfileSelected: (PatientProfile) -> Unit,
    onCreated: (PatientProfile) -> Unit
) {
    var name by remember { mutableStateOf("") }
    var rel by remember { mutableStateOf("child") }
    var blood by remember { mutableStateOf("") }

    val records = remember(activeProfile?.id, refreshTick) {
        if (activeProfile != null) db.getRecords(activeProfile.id) else emptyList()
    }
    val reminders = remember(activeProfile?.id, refreshTick) {
        if (activeProfile != null) db.getReminders(activeProfile.id) else emptyList()
    }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (activeProfile != null) {
            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text("Health Overview — ${activeProfile.fullName}", fontWeight = FontWeight.Bold)
                        Text("Records: ${records.size} • Active Reminders: ${reminders.count { it.status == "active" }}")
                        Text("Blood Group: ${activeProfile.bloodGroup ?: "Not documented"}", style = MaterialTheme.typography.bodySmall)
                        Text("Allergies: ${activeProfile.allergies.joinToString(", ").ifEmpty { "None documented" }}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text("Family Profiles (${profiles.size})", fontWeight = FontWeight.Bold)
                    for (p in profiles) {
                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                            Text("${p.fullName} (${p.relationshipType})", modifier = Modifier.weight(1f))
                            TextButton(onClick = { onProfileSelected(p) }) { Text("Select") }
                        }
                    }
                    HorizontalDivider(Modifier.padding(vertical = 6.dp))
                    Text("Add Family Member", fontWeight = FontWeight.SemiBold)
                    OutlinedTextField(value = name, onValueChange = { name = it }, label = { Text("Full Name") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = rel, onValueChange = { rel = it }, label = { Text("Relationship (self/spouse/child/parent)") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = blood, onValueChange = { blood = it }, label = { Text("Blood Group (optional)") }, modifier = Modifier.fillMaxWidth())
                    Button(onClick = {
                        if (name.isNotBlank()) {
                            val created = db.createProfile(user.id, name, null, rel.ifBlank { "other" }, blood, emptyList(), emptyList())
                            name = ""; blood = ""
                            onCreated(created)
                        }
                    }) { Text("Create Profile") }
                }
            }
        }
    }
}

@Composable
private fun DocumentsTab(
    context: Context,
    db: LocalHealthDb,
    user: UserAccount,
    profile: PatientProfile,
    refreshTick: Int,
    onDone: (String) -> Unit
) {
    val docs = remember(profile.id, refreshTick) { db.getDocuments(profile.id) }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            runCatching {
                val filename = resolveFilename(context, uri)
                val mime = context.contentResolver.getType(uri) ?: "application/octet-stream"
                val bytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: error("Cannot read file")
                val sha = SecurityUtils.sha256Bytes(bytes)
                val dupId = db.findDuplicateDocId(profile.id, sha)
                val docId = UUID.randomUUID().toString()
                val recId = UUID.randomUUID().toString()
                val res = LocalDocIntelligence.process(bytes, mime, filename, profile.id, recId, db.getRecords(profile.id))

                val dir = File(context.filesDir, "documents/${profile.id}").apply { mkdirs() }
                val dest = File(dir, "$docId-$filename")
                dest.writeBytes(bytes)

                val nowIso = Instant.now().toString()
                db.insertDocument(
                    StoredDocument(
                        id = docId, profileId = profile.id, originalFilename = filename,
                        storedPath = dest.absolutePath, mimeType = res.canonicalMime,
                        fileSizeBytes = bytes.size.toLong(), sha256Hash = sha,
                        category = res.category, documentDate = res.documentDate,
                        providerName = res.providerName, ocrStatus = res.ocrStatus,
                        ocrText = res.ocrText, extractionConfidence = res.confidence,
                        duplicateOfDocumentId = dupId, createdAt = nowIso
                    ),
                    user.id
                )

                val vStat = if (res.conflicts.isNotEmpty()) "conflicting" else "ai_extracted"
                db.insertRecord(
                    HealthRecord(
                        id = recId, profileId = profile.id, sourceDocumentId = docId,
                        recordType = if (res.category == "lab_report") "lab_test" else if (res.category == "prescription") "prescription" else "observation",
                        title = "${res.category.replace('_', ' ')}: $filename",
                        eventDate = res.documentDate ?: LocalDate.now().toString(),
                        providerName = res.providerName,
                        summaryText = res.ocrText.take(400).ifBlank { "Stored locally (${res.ocrStatus}); review & edit details." },
                        verificationStatus = vStat,
                        sourceOrigin = "ai",
                        conflictNotes = res.conflicts.joinToString("; ").takeIf { it.isNotBlank() }
                    ),
                    res.labs,
                    user.id
                )
                onDone("Stored & processed '$filename' locally (OCR: ${res.ocrStatus}). Review draft in Timeline.")
            }.onFailure {
                onDone("Upload rejected: ${it.message}")
            }
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(onClick = { picker.launch("*/*") }, modifier = Modifier.fillMaxWidth()) {
            Text("Import Document (PDF / Image / TXT) Locally")
        }
        LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            items(docs) { d ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(10.dp)) {
                        Text(d.originalFilename, fontWeight = FontWeight.Bold)
                        Text("${d.category} • OCR: ${d.ocrStatus} • Conf: ${d.extractionConfidence}", style = MaterialTheme.typography.labelSmall)
                        if (d.duplicateOfDocumentId != null) {
                            Text("Duplicate SHA-256 detected", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.labelSmall)
                        }
                        TextButton(onClick = {
                            File(d.storedPath).delete()
                            db.deleteDocument(d.id, profile.id, user.id)
                            onDone("Deleted '${d.originalFilename}'")
                        }) { Text("Delete") }
                    }
                }
            }
        }
    }
}

@Composable
private fun TimelineTab(
    db: LocalHealthDb,
    user: UserAccount,
    profile: PatientProfile,
    refreshTick: Int,
    onDone: (String) -> Unit
) {
    var search by remember { mutableStateOf("") }
    var title by remember { mutableStateOf("") }
    var summary by remember { mutableStateOf("") }
    val records = remember(profile.id, refreshTick, search) {
        db.getRecords(profile.id).filter {
            search.isBlank() || it.title.contains(search, true) || it.summaryText.contains(search, true)
        }
    }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            OutlinedTextField(value = search, onValueChange = { search = it }, label = { Text("Search Timeline") }, modifier = Modifier.fillMaxWidth())
        }
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(10.dp)) {
                    Text("Add Manual Observation", fontWeight = FontWeight.Bold)
                    OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Title (e.g. BP Check)") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = summary, onValueChange = { summary = it }, label = { Text("Details") }, modifier = Modifier.fillMaxWidth())
                    Button(onClick = {
                        if (title.isNotBlank()) {
                            db.insertRecord(
                                HealthRecord(
                                    id = UUID.randomUUID().toString(), profileId = profile.id,
                                    recordType = "observation", title = title.trim(),
                                    eventDate = LocalDate.now().toString(), summaryText = summary.trim(),
                                    verificationStatus = "patient_entered", sourceOrigin = "patient"
                                ),
                                emptyList(),
                                user.id
                            )
                            title = ""; summary = ""
                            onDone("Saved patient-entered record")
                        }
                    }) { Text("Save Record") }
                }
            }
        }
        items(records) { r ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(10.dp)) {
                    Text(r.title, fontWeight = FontWeight.Bold)
                    Text("${r.eventDate} • ${r.recordType} • [${r.verificationStatus}]", style = MaterialTheme.typography.labelSmall)
                    if (r.summaryText.isNotBlank()) Text(r.summaryText, style = MaterialTheme.typography.bodySmall)
                    r.conflictNotes?.let { Text("Conflict: $it", color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
                    if (r.verificationStatus in listOf("ai_extracted", "unverified", "conflicting")) {
                        TextButton(onClick = {
                            db.updateVerificationStatus(r.id, profile.id, "patient_confirmed", user.id, "patient", "Confirmed by patient")
                            onDone("Confirmed '${r.title}'")
                        }) { Text("Confirm Record") }
                    }
                }
            }
        }
    }
}

@Composable
private fun InsightsTab(db: LocalHealthDb, profile: PatientProfile, refreshTick: Int) {
    val labs = remember(profile.id, refreshTick) { db.getLabMeasurements(profile.id) }
    val grouped = labs.groupBy { it.testName }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Text("Documented Lab Series (Measurements Only — Not a Diagnosis)", style = MaterialTheme.typography.labelMedium)
        }
        if (grouped.isEmpty()) {
            item { Text("No numeric lab measurements documented yet for ${profile.fullName}.") }
        } else {
            grouped.forEach { (testName, pts) ->
                item {
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text(testName, fontWeight = FontWeight.Bold)
                            val nums = pts.mapNotNull { it.valueNumeric }
                            if (nums.size >= 2) {
                                Canvas(modifier = Modifier.fillMaxWidth().height(90.dp).padding(vertical = 8.dp)) {
                                    val minV = nums.min()
                                    val maxV = nums.max()
                                    val span = (maxV - minV).takeIf { it > 0.0 } ?: 1.0
                                    val stepX = size.width / (nums.size - 1)
                                    val points = nums.mapIndexed { idx, v ->
                                        val x = idx * stepX
                                        val y = size.height - (((v - minV) / span) * size.height).toFloat()
                                        Offset(x, y)
                                    }
                                    for (i in 0 until points.size - 1) {
                                        drawLine(Color(0xFF0F766E), points[i], points[i + 1], strokeWidth = 5f)
                                    }
                                    for (pt in points) {
                                        drawCircle(Color(0xFF2E1065), radius = 8f, center = pt)
                                    }
                                }
                            }
                            pts.forEach { p ->
                                Text("• ${p.measuredAt}: ${p.valueText} ${p.unit ?: ""} [${p.verificationStatus}]", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AiCompanionTab(
    context: Context,
    db: LocalHealthDb,
    user: UserAccount,
    profile: PatientProfile,
    refreshTick: Int,
    onDone: (String) -> Unit
) {
    var question by remember { mutableStateOf("") }
    var mode by remember { mutableStateOf("record_qa") }
    val history = remember(profile.id, refreshTick) { db.getAiHistory(profile.id) }
    val modelInfo = remember(refreshTick) { LocalModelManager.getStatus(context, db) }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Card(modifier = Modifier.fillMaxWidth()) {
            Text(modelInfo.statusMessage, modifier = Modifier.padding(10.dp), style = MaterialTheme.typography.bodySmall)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = mode == "record_qa", onClick = { mode = "record_qa" }, label = { Text("Record Q&A") })
            FilterChip(selected = mode == "general_education", onClick = { mode = "general_education" }, label = { Text("Education") })
            TextButton(onClick = {
                db.clearAiHistory(profile.id, user.id)
                onDone("Cleared AI history for ${profile.fullName}")
            }) { Text("Clear") }
        }
        OutlinedTextField(value = question, onValueChange = { question = it }, label = { Text("Ask about ${profile.fullName}'s records") }, modifier = Modifier.fillMaxWidth())
        Button(onClick = {
            if (question.isNotBlank()) {
                LocalAiEngine.ask(db, profile, question, mode)
                question = ""
                onDone("Companion answered locally")
            }
        }, modifier = Modifier.fillMaxWidth()) { Text("Ask On-Device Companion") }

        LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            items(history.reversed()) { h ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(10.dp)) {
                        Text("[${h.mode}] You: ${h.userMessage}", fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.height(4.dp))
                        Text(h.assistantResponse, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

@Composable
private fun RemindersTab(
    context: Context,
    db: LocalHealthDb,
    user: UserAccount,
    profile: PatientProfile,
    refreshTick: Int,
    onDone: (String) -> Unit
) {
    var title by remember { mutableStateOf("") }
    var instructions by remember { mutableStateOf("") }
    val reminders = remember(profile.id, refreshTick) { db.getReminders(profile.id) }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(10.dp)) {
                    Text("Create Local Reminder (Works in Airplane Mode)", fontWeight = FontWeight.Bold)
                    OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Title (e.g. Metformin 500mg)") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = instructions, onValueChange = { instructions = it }, label = { Text("Instructions") }, modifier = Modifier.fillMaxWidth())
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            if (title.isNotBlank()) {
                                val sched = Instant.now().plus(1, ChronoUnit.HOURS).toString()
                                db.createReminder(profile.id, "medication", title, instructions.ifBlank { null }, sched, "daily", user.id)
                                ReminderNotificationWorker.scheduleLocal(context, "JeevaCare Reminder", title, delaySeconds = 3)
                                title = ""; instructions = ""
                                onDone("Reminder created & local notification scheduled (3s)")
                            }
                        }) { Text("Save & Notify") }
                    }
                }
            }
        }
        items(reminders) { r ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(10.dp)) {
                    Text(r.title, fontWeight = FontWeight.Bold)
                    Text("${r.reminderType} • ${r.status} • ${r.repeatRule}", style = MaterialTheme.typography.labelSmall)
                    Row {
                        TextButton(onClick = {
                            db.logReminderAction(r.id, profile.id, "completed", user.id)
                            onDone("Marked '${r.title}' completed (self-reported)")
                        }) { Text("Done (Self-Reported)") }
                        TextButton(onClick = {
                            db.logReminderAction(r.id, profile.id, "skipped", user.id)
                            onDone("Skipped '${r.title}'")
                        }) { Text("Skip") }
                    }
                }
            }
        }
    }
}

@Composable
private fun ShareAndBackupTab(
    context: Context,
    db: LocalHealthDb,
    user: UserAccount,
    profile: PatientProfile,
    refreshTick: Int,
    onDone: (String) -> Unit
) {
    val records = remember(profile.id, refreshTick) { db.getRecords(profile.id) }
    val clinicians = remember(refreshTick) { db.getClinicians() }
    val shares = remember(profile.id, refreshTick) { db.getSharesForProfile(profile.id) }

    val restorePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            val txt = context.contentResolver.openInputStream(uri)?.bufferedReader()?.readText() ?: ""
            BackupService.restoreUserBackup(db, user.id, txt)
                .onSuccess { count -> onDone("Restored $count record(s) from backup") }
                .onFailure { onDone("Restore failed: ${it.message}") }
        }
    }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Export & Backup (100% On-Device)", fontWeight = FontWeight.Bold)
                    Button(onClick = {
                        val pdf = LocalPdfExporter.exportSummaryPdf(context, "JeevaCare Health Summary", profile, records)
                        db.logAudit(user.id, "patient", "pdf_exported_standalone", "patient_profile", profile.id, profile.id)
                        onDone("PDF exported: ${pdf.name}")
                    }, modifier = Modifier.fillMaxWidth()) { Text("Generate PDF Health Summary") }

                    Button(onClick = {
                        val bak = BackupService.exportUserBackup(context, db, user.id)
                        onDone("Backup saved: ${bak.name}")
                    }, modifier = Modifier.fillMaxWidth()) { Text("Export Portable JSON Backup") }

                    OutlinedButton(onClick = { restorePicker.launch("application/json") }, modifier = Modifier.fillMaxWidth()) {
                        Text("Restore From Backup JSON")
                    }
                }
            }
        }
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text("Grant Clinician Consent", fontWeight = FontWeight.Bold)
                    val targetClin = clinicians.firstOrNull()
                    if (targetClin != null && records.isNotEmpty()) {
                        Text("Clinician: ${targetClin.fullName}")
                        Button(onClick = {
                            db.createShare(profile.id, user.id, targetClin.id, records.map { it.id }, "Consultation Review", 48)
                            onDone("Granted 48h consent to ${targetClin.fullName}")
                        }) { Text("Share All ${records.size} Records (48h)") }
                    } else {
                        Text("Add at least 1 record to share with a clinician.")
                    }
                }
            }
        }
        items(shares) { s ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Row(modifier = Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(s.clinicianName ?: s.clinicianUserId, fontWeight = FontWeight.SemiBold)
                        Text("${s.allowedRecordIds.size} records • ${if (s.revokedAt != null) "Revoked" else "Active"}", style = MaterialTheme.typography.labelSmall)
                    }
                    if (s.revokedAt == null) {
                        TextButton(onClick = {
                            db.revokeShare(s.id, profile.id, user.id)
                            onDone("Revoked clinician consent")
                        }) { Text("Revoke") }
                    }
                }
            }
        }
    }
}
