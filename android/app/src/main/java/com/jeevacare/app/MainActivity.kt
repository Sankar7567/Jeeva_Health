package com.jeevacare.app

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.data.UserAccount
import com.jeevacare.app.ui.AdminPortalScreen
import com.jeevacare.app.ui.ClinicianPortalScreen
import com.jeevacare.app.ui.PatientPortalScreen

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            var darkTheme by remember { mutableStateOf(false) }
            MaterialTheme(
                colorScheme = if (darkTheme) darkColorScheme() else lightColorScheme()
            ) {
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
fun StandaloneJeevaCareRoot(darkTheme: Boolean, onToggleTheme: () -> Unit) {
    val context = LocalContext.current
    val db = remember { LocalHealthDb(context) }
    val prefs = remember { context.getSharedPreferences("jeevacare_standalone", Context.MODE_PRIVATE) }

    var sessionToken by remember { mutableStateOf(prefs.getString("session_token", null)) }
    var currentUser by remember { mutableStateOf<UserAccount?>(db.getUserByToken(sessionToken)) }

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
    var mode by remember { mutableStateOf("login") } // login | register | reset
    var fullName by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("patient@jeevacare.local") }
    var password by remember { mutableStateOf("DemoPatient@123") }
    var recoveryCode by remember { mutableStateOf("") }
    var message by remember { mutableStateOf<String?>(null) }

    Column(
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Text("JeevaCare Mobile", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text("100% Standalone On-Device Health Companion (Android 8.1+)", style = MaterialTheme.typography.bodySmall)
        Text("Accounts & records belong to this device unless exported via Backup.", style = MaterialTheme.typography.labelSmall)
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
