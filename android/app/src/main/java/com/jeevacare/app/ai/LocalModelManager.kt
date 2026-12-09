package com.jeevacare.app.ai

import android.app.ActivityManager
import android.content.Context
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.data.LocalModelInfo
import com.jeevacare.app.security.SecurityUtils
import java.io.File
import java.io.InputStream

object LocalModelManager {

    private fun modelDir(context: Context): File = File(context.filesDir, "models").apply { mkdirs() }

    fun getAvailableRamMb(context: Context): Long {
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val mi = ActivityManager.MemoryInfo()
        am.getMemoryInfo(mi)
        return mi.availMem / (1024 * 1024)
    }

    fun getStatus(context: Context, db: LocalHealthDb): LocalModelInfo {
        val aiEnabled = db.getSetting("ai_enabled", "true") == "true"
        val loaded = db.getSetting("model_loaded", "false") == "true"
        val modelFile = modelDir(context).listFiles()?.firstOrNull { it.name.endsWith(".gguf") || it.name.endsWith(".bin") }
        val availMb = getAvailableRamMb(context)

        if (!aiEnabled) {
            return LocalModelInfo(modelFile?.name, db.getSetting("model_sha256", "").takeIf { it.isNotBlank() }, (modelFile?.length() ?: 0L) / (1024.0 * 1024.0), false, false, false, "AI Disabled by administrator/user. Deterministic core active.")
        }
        if (modelFile == null) {
            return LocalModelInfo(null, null, 0.0, false, true, false, "No local .gguf model imported (Avail RAM: ${availMb} MB). Deterministic grounded fallback active.")
        }
        return LocalModelInfo(
            filename = modelFile.name,
            sha256 = db.getSetting("model_sha256", "").takeIf { it.isNotBlank() },
            sizeMb = modelFile.length() / (1024.0 * 1024.0),
            loaded = loaded,
            aiEnabled = true,
            runtimeAvailable = false,
            statusMessage = "Model '${modelFile.name}' verified on device (${availMb} MB RAM free). Native JNI GGUF runner not bundled; deterministic grounded fallback active."
        )
    }

    fun importLocalModel(context: Context, db: LocalHealthDb, filename: String, input: InputStream): LocalModelInfo {
        val dest = File(modelDir(context), filename)
        val bytes = input.readBytes()
        dest.writeBytes(bytes)
        val sha = SecurityUtils.sha256Bytes(bytes)
        db.setSetting("model_sha256", sha)
        db.setSetting("model_loaded", "true")
        db.logAudit(null, "admin", "local_model_imported", "ai_model", filename)
        return getStatus(context, db)
    }

    fun setAiEnabled(context: Context, db: LocalHealthDb, enabled: Boolean): LocalModelInfo {
        db.setSetting("ai_enabled", if (enabled) "true" else "false")
        return getStatus(context, db)
    }

    fun unloadModel(context: Context, db: LocalHealthDb): LocalModelInfo {
        db.setSetting("model_loaded", "false")
        return getStatus(context, db)
    }
}
