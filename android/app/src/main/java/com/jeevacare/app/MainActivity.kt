package com.jeevacare.app

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.jeevacare.app.ai.ModelProvisioningWorker
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.data.UserAccount
import com.jeevacare.app.ui.AdminPortalScreen
import com.jeevacare.app.ui.ClinicianPortalScreen
import com.jeevacare.app.ui.PatientPortalScreen
import com.jeevacare.app.ui.theme.JeevaCareTheme
import kotlinx.coroutines.delay

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            var darkTheme by remember { mutableStateOf(false) }
            JeevaCareTheme(darkTheme = darkTheme) {
                Surface(modifier = Modifier.fillMaxSize()) {
                    StandaloneJeevaCareRoot(
                        darkTheme = darkTheme,
                        onToggleTheme = { darkTheme = !darkTheme }
                    )
                }
            }
        }
    }
}

@Composable
fun JeevaCareBrandMark(modifier: Modifier = Modifier.size(48.dp)) {
    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        drawArc(
            color = Color(0xFF145B52),
            startAngle = 130f,
            sweepAngle = 265f,
            useCenter = false,
            topLeft = Offset(w * 0.10f, h * 0.10f),
            size = Size(w * 0.80f, h * 0.80f),
            style = Stroke(width = w * 0.10f, cap = StrokeCap.Round)
        )
        drawArc(
            color = Color(0xFF79C5B2),
            startAngle = 310f,
            sweepAngle = 250f,
            useCenter = false,
            topLeft = Offset(w * 0.22f, h * 0.22f),
            size = Size(w * 0.56f, h * 0.56f),
            style = Stroke(width = w * 0.08f, cap = StrokeCap.Round)
        )
        drawCircle(color = Color(0xFFC98369), radius = w * 0.12f, center = Offset(w * 0.5f, h * 0.5f))
    }
}

@Composable
fun StandaloneJeevaCareRoot(darkTheme: Boolean, onToggleTheme: () -> Unit) {
    val context = LocalContext.current
    val db = remember { LocalHealthDb(context) }
    val prefs = remember { context.getSharedPreferences("jeevacare_standalone", Context.MODE_PRIVATE) }

    var showSplash by remember { mutableStateOf(true) }
    var sessionToken by remember { mutableStateOf(prefs.getString("session_token", null)) }
    var currentUser by remember { mutableStateOf<UserAccount?>(db.getUserByToken(sessionToken)) }

    LaunchedEffect(Unit) {
        // Trigger automatic background AI provisioning check without blocking app startup
        ModelProvisioningWorker.enqueue(context, allowMobileData = false)
        delay(650)
        showSplash = false
    }

    if (showSplash) {
        Column(
            modifier = Modifier.fillMaxSize(),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            JeevaCareBrandMark(modifier = Modifier.size(92.dp))
            Spacer(Modifier.height(16.dp))
            Text("JeevaCare", style = MaterialTheme.typography.headlineLarge, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
            Text("Personal Health OS • Local-First", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        return
    }

    if (currentUser == null) {
        StandaloneAuthScreen(
            db = db,
            onAuthenticated = { user, token ->
                prefs.edit().putString("session_token", token).apply()
                sessionToken = token
                currentUser = user
            }
        )
        return
    }

    val logout = {
        db.logout(sessionToken)
        prefs.edit().remove("session_token").apply()
        sessionToken = null
        currentUser = null
    }

    when (currentUser!!.role) {
        "clinician" -> ClinicianPortalScreen(currentUser!!, db, darkTheme, onToggleTheme, logout)
        "admin" -> AdminPortalScreen(currentUser!!, db, darkTheme, onToggleTheme, logout)
        else -> PatientPortalScreen(currentUser!!, db, darkTheme, onToggleTheme, logout)
    }
}

@Composable
fun StandaloneAuthScreen(
    db: LocalHealthDb,
    onAuthenticated: (UserAccount, String) -> Unit
) {
    var mode by remember { mutableStateOf("login") }
    var fullName by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("patient@jeevacare.local") }
    var password by remember { mutableStateOf("DemoPatient@123") }
    var recoveryCode by remember { mutableStateOf("") }
    var message by remember { mutableStateOf<String?>(null) }

    Column(
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            JeevaCareBrandMark(modifier = Modifier.size(44.dp))
            Column {
                Text("JeevaCare", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
                Text("Standalone Personal Health OS (Android 8.1+)", style = MaterialTheme.typography.bodySmall)
            }
        }
        Spacer(Modifier.height(6.dp))
        Text("All accounts & records stay private on this device unless exported.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(14.dp))

        if (mode == "register") {
            OutlinedTextField(value = fullName, onValueChange = { fullName = it }, label = { Text("Full Name") }, modifier = Modifier.fillMaxWidth())
            Spacer(Modifier.height(6.dp))
        }
        OutlinedTextField(value = email, onValueChange = { email = it }, label = { Text("Email") }, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(6.dp))
        if (mode == "reset") {
            OutlinedTextField(value = recoveryCode, onValueChange = { recoveryCode = it }, label = { Text("Recovery Code (JC-...)") }, modifier = Modifier.fillMaxWidth())
            Spacer(Modifier.height(6.dp))
        }
        OutlinedTextField(
            value = password,
            onValueChange = { password = it },
            label = { Text(if (mode == "reset") "New Password" else "Password") },
            visualTransformation = PasswordVisualTransformation(),
            modifier = Modifier.fillMaxWidth()
        )
        message?.let {
            Spacer(Modifier.height(8.dp))
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }
        Spacer(Modifier.height(12.dp))

        Button(
            onClick = {
                message = null
                when (mode) {
                    "login" -> {
                        db.login(email, password)
                            .onSuccess { (u, tok) -> onAuthenticated(u, tok) }
                            .onFailure { message = it.message }
                    }
                    "register" -> {
                        if (password.length < 8) {
                            message = "Password must be at least 8 characters."
                        } else {
                            db.registerPatient(fullName, email, password)
                                .onSuccess { (_, recCode) ->
                                    db.login(email, password).onSuccess { (u, tok) ->
                                        onAuthenticated(u, tok)
                                    }
                                    message = "Registered! Save recovery code: $recCode"
                                }
                                .onFailure { message = it.message }
                        }
                    }
                    "reset" -> {
                        db.resetPasswordWithRecoveryCode(email, recoveryCode, password)
                            .onSuccess {
                                mode = "login"
                                message = "Password updated. Sign in now."
                            }
                            .onFailure { message = it.message }
                    }
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(when (mode) { "register" -> "Register Locally"; "reset" -> "Reset Password"; else -> "Sign In Locally" })
        }

        Row(modifier = Modifier.align(Alignment.CenterHorizontally)) {
            TextButton(onClick = { mode = if (mode == "login") "register" else "login" }) {
                Text(if (mode == "login") "Register" else "Back to Login")
            }
            TextButton(onClick = { mode = "reset" }) { Text("Forgot Password?") }
        }
        Spacer(Modifier.height(8.dp))
        Text("Demo Quick-Fill (Synthetic Data):", style = MaterialTheme.typography.labelSmall)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            OutlinedButton(onClick = { email = "patient@jeevacare.local"; password = "DemoPatient@123" }) { Text("Patient") }
            OutlinedButton(onClick = { email = "clinician@jeevacare.local"; password = "DemoClinician@123" }) { Text("Clinician") }
            OutlinedButton(onClick = { email = "admin@jeevacare.local"; password = "DemoAdmin@123" }) { Text("Admin") }
        }
    }
}
