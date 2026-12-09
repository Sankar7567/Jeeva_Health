package com.jeevacare.app.ai

import android.content.Context
import androidx.work.*
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.security.SecurityUtils
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

class ModelProvisioningWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {

    override fun doWork(): Result {
        val db = LocalHealthDb(applicationContext)
        val plan = ModelRegistry.createPlan(applicationContext)
        val model = plan.selectedModel

        if (!plan.storageCompatible) {
            db.setSetting("provision_stage", "failed: ${plan.reason}")
            return Result.failure()
        }

        val modelsDir = File(applicationContext.filesDir, "models").apply { mkdirs() }
        val finalFile = File(modelsDir, model.filename)
        if (finalFile.exists() && finalFile.length() > 1_000_000L) {
            db.setSetting("provision_stage", "installed")
            return Result.success()
        }

        val partFile = File(modelsDir, "${model.filename}.part")
        return try {
            db.setSetting("provision_stage", "downloading")
            val existingBytes = if (partFile.exists()) partFile.length() else 0L
            val conn = (URL(model.sourceUrl).openConnection() as HttpURLConnection).apply {
                connectTimeout = 10_000
                readTimeout = 30_000
                if (existingBytes > 0) setRequestProperty("Range", "bytes=$existingBytes-")
            }
            val code = conn.responseCode
            if (code !in listOf(200, 206)) {
                conn.disconnect()
                db.setSetting("provision_stage", "waiting_for_network (HTTP $code)")
                return Result.retry()
            }

            val append = code == 206 && existingBytes > 0
            val total = existingBytes + conn.contentLengthLong.coerceAtLeast(0L)
            var downloaded = if (append) existingBytes else 0L

            conn.inputStream.use { input ->
                java.io.FileOutputStream(partFile, append).use { out ->
                    val buf = ByteArray(16 * 1024)
                    var read: Int
                    while (input.read(buf).also { read = it } != -1) {
                        if (isStopped) {
                            db.setSetting("provision_stage", "paused")
                            return Result.retry()
                        }
                        out.write(buf, 0, read)
                        downloaded += read
                        setProgressAsync(workDataOf("bytes" to downloaded, "total" to total))
                    }
                }
            }
            conn.disconnect()

            db.setSetting("provision_stage", "verifying")
            val header = partFile.inputStream().use { s -> ByteArray(4).also { s.read(it) } }
            if (header.toString(Charsets.US_ASCII) != "GGUF") {
                partFile.delete()
                db.setSetting("provision_stage", "failed: invalid GGUF header")
                return Result.failure()
            }

            val sha = SecurityUtils.sha256Bytes(partFile.readBytes())
            if (finalFile.exists()) finalFile.delete()
            partFile.renameTo(finalFile)
            db.setSetting("model_sha256", sha)
            db.setSetting("model_loaded", "true")
            db.setSetting("provision_stage", "installed")
            db.logAudit(null, "system", "ai_model_provisioned", "ai_model", model.filename)
            Result.success()
        } catch (e: Exception) {
            db.setSetting("provision_stage", "waiting_for_network (${e.javaClass.simpleName})")
            Result.retry()
        }
    }

    companion object {
        fun enqueue(context: Context, allowMobileData: Boolean = false) {
            val netType = if (allowMobileData) NetworkType.CONNECTED else NetworkType.UNMETERED
            val req = OneTimeWorkRequestBuilder<ModelProvisioningWorker>()
                .setConstraints(Constraints.Builder().setRequiredNetworkType(netType).build())
                .build()
            WorkManager.getInstance(context).enqueueUniqueWork(
                "jeevacare_ai_provisioning",
                ExistingWorkPolicy.KEEP,
                req
            )
        }
    }
}
