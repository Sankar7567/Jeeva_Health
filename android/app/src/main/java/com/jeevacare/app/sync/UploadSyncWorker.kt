package com.jeevacare.app.sync

import android.content.Context
import androidx.work.Constraints
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import com.jeevacare.app.data.LocalHealthDb
import com.jeevacare.app.network.ApiClient
import java.io.File

class UploadSyncWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {

    override fun doWork(): Result {
        val db = LocalHealthDb(applicationContext)
        val api = ApiClient(applicationContext)
        if (api.authToken == null) return Result.success()

        val pending = db.getPendingUploads(null)
        if (pending.isEmpty()) return Result.success()

        var anyRetryNeeded = false
        for (item in pending) {
            val f = File(item.filePath)
            if (!f.exists()) {
                db.updateUploadStatus(item.clientUploadId, "failed", "Local file missing")
                continue
            }
            try {
                db.updateUploadStatus(item.clientUploadId, "uploading", null)
                api.uploadDocument(
                    profileId = item.profileId,
                    file = f,
                    originalFilename = item.originalFilename,
                    mimeType = item.mimeType,
                    category = item.category,
                    clientUploadId = item.clientUploadId
                )
                db.updateUploadStatus(item.clientUploadId, "synced", null)
                f.delete()
            } catch (e: Exception) {
                db.updateUploadStatus(item.clientUploadId, "queued", e.message)
                anyRetryNeeded = true
            }
        }
        return if (anyRetryNeeded) Result.retry() else Result.success()
    }

    companion object {
        fun enqueue(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()
            val req = OneTimeWorkRequestBuilder<UploadSyncWorker>()
                .setConstraints(constraints)
                .build()
            WorkManager.getInstance(context).enqueueUniqueWork(
                "jeevacare_upload_sync",
                ExistingWorkPolicy.REPLACE,
                req
            )
        }
    }
}
