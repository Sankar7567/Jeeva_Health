package com.jeevacare.app.sync

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED) {
            ReminderNotificationWorker.scheduleLocal(
                context,
                "JeevaCare Reminders Active",
                "Local reminders are active on this device.",
                delaySeconds = 5
            )
        }
    }
}
