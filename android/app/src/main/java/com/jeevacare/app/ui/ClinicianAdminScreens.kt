package com.jeevacare.app.ui

import androidx.activity.compose.rememberLauncherForActivityResult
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
import androidx.compose.ui.unit.dp
import com.jeevacare.app.ai.LocalModelManager
import com.jeevacare.app.ai.ModelProvisioningWorker
import com.jeevacare.app.ai.ModelRegistry
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.data.UserAccount
import com.jeevacare.app.domain.LocalPdfExporter

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ClinicianPortalScreen(
    user: UserAccount,
    db: LocalHealthDb,
    darkTheme: Boolean,
    onToggleTheme: () -> Unit,
    onLogout: () -> Unit
) {
    val context = LocalContext.current
    var tick by remember { mutableIntStateOf(0) }
    val shares = remember(user.id, tick) { db.getActiveSharesForClinician(user.id) }
    var selectedShareIdx by remember { mutableIntStateOf(0) }
    var noteText by remember { mutableStateOf("") }
    var statusMsg by remember { mutableStateOf<String?>(null) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("JeevaCare • Clinician") },
                actions = {
                    TextButton(onClick = onToggleTheme) { Text(if (darkTheme) "Light" else "Dark") }
                    TextButton(onClick = onLogout) { Text("Logout") }
                }
            )
        }
    ) { padding ->
        Column(modifier = Modifier.padding(padding).padding(12.dp)) {
            if (shares.isEmpty()) {
                Text("No active patient consent shares on this device. Patients must grant consent first.")
                return@Column
            }
            val share = shares[selectedShareIdx.coerceIn(0, shares.lastIndex)]
            val allowedSet = share.allowedRecordIds.toSet()
            val sharedRecords = remember(share.id, tick) {
                db.getRecords(share.profileId).filter { it.id in allowedSet }
            }
            val notes = remember(share.profileId, tick) { db.getClinicianNotes(share.profileId) }

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text("Patient: ${share.patientName ?: share.profileId}", fontWeight = FontWeight.Bold)
                    Text("Purpose: ${share.purpose} • Shared: ${sharedRecords.size} record(s)", style = MaterialTheme.typography.labelSmall)
                    statusMsg?.let { Text(it, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.bodySmall) }
                    Button(onClick = {
                        val prof = db.readableDatabase.rawQuery(
                            "SELECT id, account_user_id, full_name, date_of_birth, relationship_type, blood_group FROM patient_profiles WHERE id = ?",
                            arrayOf(share.profileId)
                        ).use { c ->
                            c.moveToFirst()
                            com.jeevacare.app.data.PatientProfile(c.getString(0), c.getString(1), c.getString(2), c.getString(3), c.getString(4), c.getString(5))
                        }
                        val pdf = LocalPdfExporter.exportSummaryPdf(context, "JeevaCare Clinician Handover", prof, sharedRecords, notes, "jeevacare-handover")
                        db.logAudit(user.id, "clinician", "clinician_handover_exported", "patient_profile", share.profileId, share.profileId)
                        statusMsg = "Handover PDF exported: ${pdf.name}"
                    }) { Text("Export Handover PDF") }
                }
            }
            Spacer(Modifier.height(8.dp))

            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(sharedRecords) { r ->
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(10.dp)) {
                            Text(r.title, fontWeight = FontWeight.Bold)
                            Text("${r.eventDate} • [${r.verificationStatus}]", style = MaterialTheme.typography.labelSmall)
                            Text(r.summaryText, style = MaterialTheme.typography.bodySmall)
                            Row {
                                TextButton(onClick = {
                                    db.updateVerificationStatus(r.id, share.profileId, "clinician_verified", user.id, "clinician", "Verified by clinician")
                                    statusMsg = "Verified '${r.title}'"
                                    tick++
                                }) { Text("Verify") }
                                TextButton(onClick = {
                                    db.updateVerificationStatus(r.id, share.profileId, "conflicting", user.id, "clinician", "Flagged conflicting")
                                    statusMsg = "Flagged '${r.title}' conflicting"
                                    tick++
                                }) { Text("Flag Conflict") }
                            }
                        }
                    }
                }
                item {
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(10.dp)) {
                            Text("Add Clinical Note", fontWeight = FontWeight.Bold)
                            OutlinedTextField(value = noteText, onValueChange = { noteText = it }, label = { Text("Clinical Note") }, modifier = Modifier.fillMaxWidth())
                            Button(onClick = {
                                if (noteText.isNotBlank()) {
                                    db.addClinicianNote(share.profileId, user.id, share.id, noteText.trim(), null)
                                    noteText = ""
                                    statusMsg = "Clinical note saved"
                                    tick++
                                }
                            }) { Text("Save Note") }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AdminPortalScreen(
    user: UserAccount,
    db: LocalHealthDb,
    darkTheme: Boolean,
    onToggleTheme: () -> Unit,
    onLogout: () -> Unit
) {
    val context = LocalContext.current
    var tab by remember { mutableIntStateOf(0) }
    var tick by remember { mutableIntStateOf(0) }
    val users = remember(tick) { db.getAllUsers() }
    val logs = remember(tick) { db.getAuditLogs(100) }
    val modelInfo = remember(tick) { LocalModelManager.getStatus(context, db) }

    val modelPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            context.contentResolver.openInputStream(uri)?.use { input ->
                LocalModelManager.importLocalModel(context, db, "imported_model.gguf", input)
                tick++
            }
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("JeevaCare • Admin") },
                actions = {
                    TextButton(onClick = onToggleTheme) { Text(if (darkTheme) "Light" else "Dark") }
                    TextButton(onClick = onLogout) { Text("Logout") }
                }
            )
        },
        bottomBar = {
            NavigationBar {
                listOf("Users", "Audit Logs", "AI & System").forEachIndexed { idx, label ->
                    NavigationBarItem(
                        selected = tab == idx,
                        onClick = { tab = idx },
                        icon = { Text("${idx + 1}") },
                        label = { Text(label) }
                    )
                }
            }
        }
    ) { padding ->
        Column(modifier = Modifier.padding(padding).padding(12.dp)) {
            when (tab) {
                0 -> LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    items(users) { u ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Row(modifier = Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text("${u.fullName} (${u.role})", fontWeight = FontWeight.Bold)
                                    Text(u.email, style = MaterialTheme.typography.bodySmall)
                                }
                                if (u.id != user.id) {
                                    TextButton(onClick = {
                                        db.setUserActive(u.id, !u.isActive, user.id)
                                        tick++
                                    }) { Text(if (u.isActive) "Deactivate" else "Activate") }
                                }
                            }
                        }
                    }
                }
                1 -> LazyColumn(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    items(logs) { l ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(8.dp)) {
                                Text("${l.action} (${l.outcome})", fontWeight = FontWeight.SemiBold)
                                Text("${l.actorRole} • ${l.resourceType} • ${l.createdAt.take(19)}", style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                }
                2 -> Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    val plan = remember(tick) { ModelRegistry.createPlan(context) }
                    val stage = remember(tick) { db.getSetting("provision_stage", "not_started") }
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text("JeevaCare AI Setup & Model Manager", fontWeight = FontWeight.Bold)
                            Text("Target Model: ${plan.selectedModel.displayName} (${plan.selectedModel.parameterCountLabel}, ${plan.selectedModel.license})", style = MaterialTheme.typography.bodySmall)
                            Text("Device Check: ${plan.reason}", style = MaterialTheme.typography.bodySmall)
                            Text("Provisioning Stage: $stage", style = MaterialTheme.typography.labelSmall)
                            Spacer(Modifier.height(6.dp))
                            Text(modelInfo.statusMessage, style = MaterialTheme.typography.bodySmall)
                            modelInfo.sha256?.let { Text("SHA-256: ${it.take(16)}...", style = MaterialTheme.typography.labelSmall) }
                            Spacer(Modifier.height(8.dp))
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                Button(onClick = {
                                    ModelProvisioningWorker.enqueue(context, allowMobileData = true)
                                    tick++
                                }) { Text("Auto-Setup") }
                                OutlinedButton(onClick = {
                                    LocalModelManager.setAiEnabled(context, db, !modelInfo.aiEnabled)
                                    tick++
                                }) { Text(if (modelInfo.aiEnabled) "Disable AI" else "Enable AI") }
                                OutlinedButton(onClick = { modelPicker.launch("*/*") }) { Text("Import .gguf") }
                            }
                        }
                    }
                }
            }
        }
    }
}
