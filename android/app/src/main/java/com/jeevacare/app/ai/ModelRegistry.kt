package com.jeevacare.app.ai

import android.app.ActivityManager
import android.content.Context
import android.os.StatFs

data class ModelManifestEntry(
    val id: String,
    val displayName: String,
    val version: String,
    val parameterCountLabel: String,
    val quantisation: String,
    val license: String,
    val expectedSizeBytes: Long,
    val minRamMb: Long,
    val minFreeStorageMb: Long,
    val sourceUrl: String,
    val filename: String
)

data class ProvisioningPlan(
    val selectedModel: ModelManifestEntry,
    val availableRamMb: Long,
    val freeStorageMb: Long,
    val ramCompatible: Boolean,
    val storageCompatible: Boolean,
    val compatible: Boolean,
    val reason: String
)

object ModelRegistry {
    val entries = listOf(
        ModelManifestEntry(
            id = "qwen2.5-0.5b-instruct-q4_k_m",
            displayName = "Qwen2.5-0.5B-Instruct (Q4_K_M)",
            version = "2.5-q4_k_m",
            parameterCountLabel = "494M",
            quantisation = "Q4_K_M",
            license = "Apache 2.0",
            expectedSizeBytes = 398_000_000L,
            minRamMb = 1200L,
            minFreeStorageMb = 600L,
            sourceUrl = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
            filename = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
        )
    )

    fun createPlan(context: Context): ProvisioningPlan {
        val model = entries.first()
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val mi = ActivityManager.MemoryInfo()
        am.getMemoryInfo(mi)
        val availRamMb = mi.availMem / (1024L * 1024L)

        val stat = StatFs(context.filesDir.absolutePath)
        val freeStorageMb = stat.availableBytes / (1024L * 1024L)

        val ramOk = availRamMb >= model.minRamMb
        val storageOk = freeStorageMb >= model.minFreeStorageMb
        val reason = when {
            !storageOk -> "Insufficient storage (${freeStorageMb} MB free, need ${model.minFreeStorageMb} MB)."
            !ramOk -> "Low available RAM (${availRamMb} MB free, recommended ${model.minRamMb} MB); deterministic fallback recommended."
            else -> "Device compatible (${availRamMb} MB RAM, ${freeStorageMb} MB storage free)."
        }
        return ProvisioningPlan(model, availRamMb, freeStorageMb, ramOk, storageOk, ramOk && storageOk, reason)
    }
}
