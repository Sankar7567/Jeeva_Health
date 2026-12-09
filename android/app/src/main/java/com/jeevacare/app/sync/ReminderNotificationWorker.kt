package com.jeevacare.app.sync

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import androidx.core.app.NotificationCompat
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import com.jeevacare.app.R
import java.util.concurrent.TimeUnit

class ReminderNotificationWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {

    override fun doWork(): Result {
        val title = inputData.getString("title") ?: "JeevaCare Health Reminder"
        val body = inputData.getString("body") ?: "Scheduled reminder"
        showNotification(applicationContext, title, body)
        return Result.success()
    }

    companion object {
        private const val CHANNEL_ID = "jeevacare_reminders"

        fun showNotification(context: Context, title: String, body: String) {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            val channel = NotificationChannel(
                CHANNEL_ID,
                "JeevaCare Reminders",
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "Local medication and follow-up reminders"
            }
            nm.createNotificationChannel(channel)

            val notif = NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_stat_jeevacare)
                .setContentTitle(title)
                .setContentText(body)
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .build()
            nm.notify((System.currentTimeMillis() % 100000).toInt(), notif)
        }

        fun scheduleLocal(context: Context, title: String, body: String, delaySeconds: Long = 5) {
            val req = OneTimeWorkRequestBuilder<ReminderNotificationWorker>()
                .setInitialDelay(delaySeconds, TimeUnit.SECONDS)
                .setInputData(workDataOf("title" to title, "body" to body))
                .build()
            WorkManager.getInstance(context).enqueue(req)
        }
    }
}
