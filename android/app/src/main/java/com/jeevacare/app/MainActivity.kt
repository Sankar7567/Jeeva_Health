package com.jeevacare.app

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.jeevacare.app.data.*
import com.jeevacare.app.network.ApiClient
import com.jeevacare.app.sync.ReminderNotificationWorker
import com.jeevacare.app.sync.UploadSyncWorker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.util.UUID

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            var darkTheme by remember { mutableStateOf(false) }
            MaterialTheme(
                colorScheme = if (darkTheme) darkColorScheme() else lightColorScheme()
            ) {
                Surface(modifier = Modifier.fillMaxSize()) {
                    JeevaCareApp(
                        darkTheme = darkTheme,
                        onToggleTheme = { darkTheme = !darkTheme }
                    )
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun JeevaCareApp(darkTheme: Boolean, onToggleTheme: () -> Unit) {
    val context = LocalContext.current
    val api = remember { ApiClient(context) }
    val db = remember { LocalHealthDb(context) }
    val scope = rememberCoroutineScope()

    var serverUrl by remember { mutableStateOf(api.baseUrl) }
    var isConnected by remember { mutableStateOf<Boolean?>(null) }
    var isLoggedIn by remember { mutableStateOf(api.authToken != null) }
    var telugu by remember { mutableStateOf(false) }

    var profiles by remember { mutableStateOf(db.getProfiles()) }
    var activeProfile by remember { mutableStateOf(profiles.firstOrNull()) }
    var records by remember { mutableStateOf<List<HealthRecord>>(emptyList()) }
    var reminders by remember { mutableStateOf<List<ReminderItem>>(emptyList()) }
    var pendingUploads by remember { mutableStateOf(db.getPendingUploads(null)) }
    var selectedTab by remember { mutableIntStateOf(0) }
    var statusMessage by remember { mutableStateOf<String?>(null) }

    fun refreshAll() {
        scope.launch {
            val healthy = withContext(Dispatchers.IO) { api.checkHealth() }
            isConnected = healthy
            pendingUploads = withContext(Dispatchers.IO) { db.getPendingUploads(activeProfile?.id) }
            if (healthy && api.authToken != null) {
                runCatching {
                    val fetchedProfiles = withContext(Dispatchers.IO) { api.fetchProfiles() }
                    withContext(Dispatchers.IO) { db.replaceProfiles(fetchedProfiles) }
                    profiles = fetchedProfiles
                    val current = fetchedProfiles.find { it.id == activeProfile?.id } ?: fetchedProfiles.firstOrNull()
                    activeProfile = current
                    if (current != null) {
                        val recs = withContext(Dispatchers.IO) { api.fetchRecords(current.id) }
                        val rems = withContext(Dispatchers.IO) { api.fetchReminders(current.id) }
                        withContext(Dispatchers.IO) {
                            db.replaceRecords(current.id, recs)
                            db.replaceReminders(current.id, rems)
                        }
                        records = recs
                        reminders = rems
                    }
                }.onFailure {
                    statusMessage = "Sync warning: ${it.message}"
                }
            } else if (activeProfile != null) {
                records = withContext(Dispatchers.IO) { db.getRecords(activeProfile!!.id) }
                reminders = withContext(Dispatchers.IO) { db.getReminders(activeProfile!!.id) }
            }
        }
    }

    LaunchedEffect(isLoggedIn, activeProfile?.id) {
        if (isLoggedIn) refreshAll()
    }

    if (!isLoggedIn) {
        AuthScreen(
            serverUrl = serverUrl,
            onServerUrlChange = {
                serverUrl = it
                api.baseUrl = it
            },
            onLoginSuccess = {
                isLoggedIn = true
                refreshAll()
            }
        )
        return
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(if (telugu) "జీవకేర్ (JeevaCare)" else "JeevaCare") },
                actions = {
                    TextButton(onClick = { telugu = !telugu }) {
                        Text(if (telugu) "EN" else "తెలుగు")
                    }
                    TextButton(onClick = onToggleTheme) {
                        Text(if (darkTheme) "Light" else "Dark")
                    }
                    TextButton(onClick = {
                        api.authToken = null
                        db.clearAll()
                        isLoggedIn = false
                    }) {
                        Text(if (telugu) "లాగౌట్" else "Logout")
                    }
                }
            )
        },
        bottomBar = {
            NavigationBar {
                val tabs = listOf(
                    if (telugu) "టైమ్‌లైన్" else "Timeline",
                    if (telugu) "పత్రాలు" else "Upload",
                    if (telugu) "రిమైండర్లు" else "Reminders",
                    if (telugu) "AI సహాయకుడు" else "Companion"
                )
                tabs.forEachIndexed { idx, label ->
                    NavigationBarItem(
                        selected = selectedTab == idx,
                        onClick = { selectedTab = idx },
                        icon = { Text("${idx + 1}") },
                        label = { Text(label) }
                    )
                }
            }
        }
    ) { padding ->
        Column(modifier = Modifier.padding(padding).padding(12.dp)) {
            // Connection & Profile Banner
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    val connText = when (isConnected) {
                        true -> "Connected to $serverUrl"
                        false -> "Offline Mode — Cached records & local queue active"
                        null -> "Checking connection..."
                    }
                    Text(connText, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(6.dp))
                    if (profiles.isNotEmpty()) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Profile: ${activeProfile?.fullName ?: "None"}", modifier = Modifier.weight(1f), fontWeight = FontWeight.SemiBold)
                            TextButton(onClick = {
                                val nextIdx = (profiles.indexOfFirst { it.id == activeProfile?.id } + 1) % profiles.size
                                activeProfile = profiles[nextIdx]
                                refreshAll()
                            }) { Text("Switch") }
                        }
                    } else {
                        Text("No profiles found. Create one in Web or below.")
                    }
                    statusMessage?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
                }
            }
            Spacer(Modifier.height(8.dp))

            when (selectedTab) {
                0 -> TimelineTab(
                    records = records,
                    onConfirm = { recId ->
                        scope.launch {
                            runCatching { withContext(Dispatchers.IO) { api.confirmRecord(recId) } }
                                .onSuccess { refreshAll() }
                                .onFailure { statusMessage = "Confirm failed (offline?): ${it.message}" }
                        }
                    },
                    onAddManual = { title, dateStr, summary ->
                        val pid = activeProfile?.id ?: return@TimelineTab
                        scope.launch {
                            runCatching { withContext(Dispatchers.IO) { api.createManualRecord(pid, "observation", title, dateStr, summary) } }
                                .onSuccess { refreshAll() }
                                .onFailure { statusMessage = "Failed: ${it.message}" }
                        }
                    }
                )
                1 -> UploadTab(
                    activeProfile = activeProfile,
                    pendingUploads = pendingUploads,
                    onQueueFile = { uri, filename, mime ->
                        val pid = activeProfile?.id ?: return@UploadTab
                        scope.launch(Dispatchers.IO) {
                            val dir = File(context.filesDir, "pending_uploads").apply { mkdirs() }
                            val clientId = UUID.randomUUID().toString()
                            val dest = File(dir, "$clientId-$filename")
                            context.contentResolver.openInputStream(uri)?.use { input ->
                                dest.outputStream().use { output -> input.copyTo(output) }
                            }
                            db.enqueueUpload(
                                PendingUpload(
                                    clientUploadId = clientId,
                                    profileId = pid,
                                    filePath = dest.absolutePath,
                                    originalFilename = filename,
                                    mimeType = mime,
                                    category = "other",
                                    status = "queued",
                                    lastError = null,
                                    createdAt = System.currentTimeMillis()
                                )
                            )
                            UploadSyncWorker.enqueue(context)
                            withContext(Dispatchers.Main) {
                                pendingUploads = db.getPendingUploads(pid)
                                statusMessage = "Queued '$filename' for local Wi-Fi sync."
                            }
                        }
                    },
                    onSyncNow = {
                        UploadSyncWorker.enqueue(context)
                        refreshAll()
                    }
                )
                2 -> RemindersTab(
                    reminders = reminders,
                    onLog = { remId, action ->
                        scope.launch {
                            runCatching { withContext(Dispatchers.IO) { api.logReminder(remId, action) } }
                                .onSuccess { refreshAll() }
                                .onFailure { statusMessage = "Offline: could not sync log" }
                        }
                    },
                    onTestLocalNotif = {
                        ReminderNotificationWorker.scheduleLocal(
                            context,
                            "JeevaCare Reminder",
                            "Local offline notification test for ${activeProfile?.fullName ?: "Patient"}",
                            delaySeconds = 2
                        )
                        statusMessage = "Local Android notification scheduled (2s)."
                    }
                )
                3 -> CompanionTab(
                    activeProfile = activeProfile,
                    telugu = telugu,
                    onAsk = { q, mode ->
                        val pid = activeProfile?.id ?: error("Select a profile first")
                        withContext(Dispatchers.IO) {
                            api.askCompanion(pid, q, mode, if (telugu) "te" else "en")
                        }
                    }
                )
            }
        }
    }
}

@Composable
fun AuthScreen(
    serverUrl: String,
    onServerUrlChange: (String) -> Unit,
    onLoginSuccess: () -> Unit
) {
    val context = LocalContext.current
    val api = remember { ApiClient(context) }
    val scope = rememberCoroutineScope()
    var email by remember { mutableStateOf("patient@jeevacare.local") }
    var password by remember { mutableStateOf("DemoPatient@123") }
    var fullName by remember { mutableStateOf("") }
    var isRegister by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    Column(
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Text("JeevaCare Mobile", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text("Local-First Health Companion (Android 8.1+)", style = MaterialTheme.typography.bodyMedium)
        Spacer(Modifier.height(16.dp))

        OutlinedTextField(
            value = serverUrl,
            onValueChange = onServerUrlChange,
            label = { Text("Laptop Backend URL (LAN Wi-Fi)") },
            modifier = Modifier.fillMaxWidth()
        )
        Spacer(Modifier.height(8.dp))
        if (isRegister) {
            OutlinedTextField(
                value = fullName,
                onValueChange = { fullName = it },
                label = { Text("Full Name") },
                modifier = Modifier.fillMaxWidth()
            )
            Spacer(Modifier.height(8.dp))
        }
        OutlinedTextField(
            value = email,
            onValueChange = { email = it },
            label = { Text("Email") },
            modifier = Modifier.fillMaxWidth()
        )
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = password,
            onValueChange = { password = it },
            label = { Text("Password") },
            visualTransformation = PasswordVisualTransformation(),
            modifier = Modifier.fillMaxWidth()
        )
        errorMsg?.let {
            Spacer(Modifier.height(8.dp))
            Text(it, color = MaterialTheme.colorScheme.error)
        }
        Spacer(Modifier.height(14.dp))
        Button(
            onClick = {
                errorMsg = null
                scope.launch {
                    val res = withContext(Dispatchers.IO) {
                        if (isRegister) api.register(fullName, email, password)
                        else api.login(email, password)
                    }
                    res.onSuccess { onLoginSuccess() }.onFailure { errorMsg = it.message }
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (isRegister) "Register" else "Sign In")
        }
        TextButton(onClick = { isRegister = !isRegister }, modifier = Modifier.align(Alignment.CenterHorizontally)) {
            Text(if (isRegister) "Already have an account? Sign In" else "Create new patient account")
        }
    }
}

@Composable
fun TimelineTab(
    records: List<HealthRecord>,
    onConfirm: (String) -> Unit,
    onAddManual: (String, String, String) -> Unit
) {
    var title by remember { mutableStateOf("") }
    var summary by remember { mutableStateOf("") }

    LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text("Quick Manual Observation", fontWeight = FontWeight.Bold)
                    OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Title (e.g. BP Check)") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(value = summary, onValueChange = { summary = it }, label = { Text("Notes / Reading") }, modifier = Modifier.fillMaxWidth())
                    Button(onClick = {
                        if (title.isNotBlank()) {
                            onAddManual(title, "2026-12-09", summary)
                            title = ""
                            summary = ""
                        }
                    }) { Text("Save Record") }
                }
            }
        }
        items(records) { r ->
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text(r.title, fontWeight = FontWeight.Bold)
                    Text("${r.eventDate} • ${r.recordType} • ${r.verificationStatus}", style = MaterialTheme.typography.labelSmall)
                    if (r.summaryText.isNotBlank()) Text(r.summaryText, style = MaterialTheme.typography.bodySmall)
                    if (r.verificationStatus == "ai_extracted" || r.verificationStatus == "unverified") {
                        TextButton(onClick = { onConfirm(r.id) }) { Text("Confirm Record") }
                    }
                }
            }
        }
    }
}

@Composable
fun UploadTab(
    activeProfile: PatientProfile?,
    pendingUploads: List<PendingUpload>,
    onQueueFile: (Uri, String, String) -> Unit,
    onSyncNow: () -> Unit
) {
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            onQueueFile(uri, "mobile_doc_${System.currentTimeMillis()}.pdf", "application/pdf")
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(
            onClick = { picker.launch("*/*") },
            enabled = activeProfile != null,
            modifier = Modifier.fillMaxWidth()
        ) { Text("Select Document (Works Offline — Queues Locally)") }
        OutlinedButton(onClick = onSyncNow, modifier = Modifier.fillMaxWidth()) {
            Text("Retry Sync Now (${pendingUploads.size} queued)")
        }
        LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            items(pendingUploads) { item ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(10.dp)) {
                        Text(item.originalFilename, fontWeight = FontWeight.SemiBold)
                        Text("Status: ${item.status} ${item.lastError ?: ""}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

@Composable
fun RemindersTab(
    reminders: List<ReminderItem>,
    onLog: (String, String) -> Unit,
    onTestLocalNotif: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(onClick = onTestLocalNotif, modifier = Modifier.fillMaxWidth()) {
            Text("Trigger Local Offline Notification (2s)")
        }
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(reminders) { r ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text(r.title, fontWeight = FontWeight.Bold)
                        Text("${r.reminderType} • ${r.status} • ${r.repeatRule}", style = MaterialTheme.typography.labelSmall)
                        Row {
                            TextButton(onClick = { onLog(r.id, "completed") }) { Text("Done (Self-Reported)") }
                            TextButton(onClick = { onLog(r.id, "skipped") }) { Text("Skip") }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun CompanionTab(
    activeProfile: PatientProfile?,
    telugu: Boolean,
    onAsk: suspend (String, String) -> AIResponse
) {
    val scope = rememberCoroutineScope()
    var question by remember { mutableStateOf("") }
    var mode by remember { mutableStateOf("record_qa") }
    var answerText by remember { mutableStateOf<String?>(null) }
    var errorText by remember { mutableStateOf<String?>(null) }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = mode == "record_qa", onClick = { mode = "record_qa" }, label = { Text("Record Q&A") })
            FilterChip(selected = mode == "general_education", onClick = { mode = "general_education" }, label = { Text("General Education") })
        }
        OutlinedTextField(
            value = question,
            onValueChange = { question = it },
            label = { Text(if (telugu) "ప్రశ్న అడగండి" else "Ask about ${activeProfile?.fullName ?: "your records"}") },
            modifier = Modifier.fillMaxWidth()
        )
        Button(
            onClick = {
                errorText = null
                scope.launch {
                    runCatching { onAsk(question, mode) }
                        .onSuccess { res ->
                            val cites = if (res.citations.isNotEmpty()) {
                                "\n\nSources:\n" + res.citations.joinToString("\n") { "• [${it.eventDate}] ${it.title} (${it.verificationStatus})" }
                            } else ""
                            answerText = "${res.answer}$cites"
                        }
                        .onFailure { errorText = "Backend unreachable (AI requires local laptop server): ${it.message}" }
                }
            },
            enabled = question.isNotBlank() && activeProfile != null,
            modifier = Modifier.fillMaxWidth()
        ) { Text("Ask Companion") }

        errorText?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        answerText?.let {
            Card(modifier = Modifier.fillMaxWidth()) {
                Text(it, modifier = Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium)
            }
        }
    }
}
