// [OWNER: M1] Headless WorkManager Worker gui thong bao Uong nuoc & Supplement khi ung dung chay nen (F03, F06)
package com.vigorai.app

import android.content.Context
import androidx.work.Worker
import androidx.work.WorkerParameters
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

class HealthReminderWorker(
    context: Context,
    params: WorkerParameters
) : Worker(context, params) {

    companion object {
        const val KEY_TASK_TYPE = "task_type"
        const val TASK_TYPE_HYDRATION = "hydration"
        const val TASK_TYPE_SUPPLEMENT = "supplement"

        const val KEY_WATER_ML = "water_ml"
        const val KEY_TARGET_WATER_ML = "target_water_ml"
        const val KEY_SUPPLEMENT_ID = "supplement_id"
        const val KEY_SUPPLEMENT_NAME = "supplement_name"
        const val KEY_DOSAGE_LABEL = "dosage_label"

        const val UNIQUE_HYDRATION_WORK = "vigorai_native_hydration_periodic"
        const val UNIQUE_SUPPLEMENT_WORK = "vigorai_native_supplement_periodic"

        private const val HYDRATION_START_MINUTES = 7 * 60 // 07:00
        private const val HYDRATION_END_MINUTES = 21 * 60 + 30 // 21:30
    }

    override fun doWork(): Result {
        when (inputData.getString(KEY_TASK_TYPE)) {
            TASK_TYPE_HYDRATION -> handleHydration()
            TASK_TYPE_SUPPLEMENT -> handleSupplement()
        }
        return Result.success()
    }

    private fun handleHydration() {
        val now = Calendar.getInstance()
        val minutesOfDay = now.get(Calendar.HOUR_OF_DAY) * 60 + now.get(Calendar.MINUTE)
        if (minutesOfDay !in HYDRATION_START_MINUTES..HYDRATION_END_MINUTES) {
            return
        }
        val currentMl = inputData.getInt(KEY_WATER_ML, 0)
        val targetMl = inputData.getInt(KEY_TARGET_WATER_ML, 2450)
        HealthNotificationHelper.showHydrationNotification(
            applicationContext,
            currentMl,
            targetMl
        )
    }

    private fun handleSupplement() {
        val supplementId = inputData.getString(KEY_SUPPLEMENT_ID)
        if (supplementId.isNullOrBlank()) return

        val dateIso = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())
        if (isSupplementTakenForDate(dateIso, supplementId)) {
            return
        }

        val name = inputData.getString(KEY_SUPPLEMENT_NAME) ?: "Thực phẩm bổ sung"
        val dosage = inputData.getString(KEY_DOSAGE_LABEL) ?: "1 liều theo lịch"
        HealthNotificationHelper.showSupplementNotification(
            applicationContext,
            supplementId,
            name,
            dosage,
            dateIso
        )
    }

    private fun isSupplementTakenForDate(dateIso: String, supplementId: String): Boolean {
        return try {
            val flutterDir = applicationContext.getDir("flutter", Context.MODE_PRIVATE)
            val logFile = File(flutterDir, "supplement_intake_log.json")
            if (!logFile.exists()) return false
            val raw = logFile.readText()
            if (raw.isBlank()) return false
            val root = JSONObject(raw)
            val arr = root.optJSONArray(dateIso) ?: return false
            for (i in 0 until arr.length()) {
                if (arr.optString(i) == supplementId) {
                    return true
                }
            }
            false
        } catch (_: Exception) {
            false
        }
    }
}
