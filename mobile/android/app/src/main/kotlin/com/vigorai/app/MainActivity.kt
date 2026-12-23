// [OWNER: M1] Android MainActivity + MethodChannel Notification Reminder & Native WorkManager Scheduling (F03, F06)
package com.vigorai.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.work.Data
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.EventChannel
import io.flutter.plugin.common.MethodChannel
import java.util.concurrent.TimeUnit

class MainActivity : FlutterFragmentActivity() {
    companion object {
        private const val CHANNEL_NAME = "com.vigorai.app/health_reminders"
        private const val REST_TIMER_CHANNEL_NAME = "com.vigorai.app/rest_timer"
        private const val REST_TIMER_EVENTS_CHANNEL_NAME = "com.vigorai.app/rest_timer_events"
        private const val REQ_NOTIFICATION_PERMISSION = 4101
        private const val REQ_REST_TIMER_PERMISSIONS = 4102
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private var restTimerEventSink: EventChannel.EventSink? = null
    private var pendingNotifPermissionResult: MethodChannel.Result? = null
    private var pendingTimerPermissionsResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL_NAME)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "showHydrationReminder" -> {
                        val currentMl = call.argument<Int>("current_ml") ?: 0
                        val targetMl = call.argument<Int>("target_ml") ?: 2450
                        val shown = HealthNotificationHelper.showHydrationNotification(
                            this,
                            currentMl,
                            targetMl
                        )
                        result.success(shown)
                    }
                    "showSupplementReminder" -> {
                        val supplementId = call.argument<String>("supplement_id") ?: ""
                        val name = call.argument<String>("supplement_name") ?: "Thực phẩm bổ sung"
                        val dosage = call.argument<String>("dosage_label") ?: "1 liều"
                        val dateIso = call.argument<String>("date_iso") ?: ""
                        val shown = HealthNotificationHelper.showSupplementNotification(
                            this,
                            supplementId,
                            name,
                            dosage,
                            dateIso
                        )
                        result.success(shown)
                    }
                    "scheduleHydrationReminders" -> {
                        val enabled = call.argument<Boolean>("enabled") ?: true
                        val currentMl = call.argument<Int>("current_ml") ?: 0
                        val targetMl = call.argument<Int>("target_ml") ?: 2450
                        scheduleHydrationWork(enabled, currentMl, targetMl)
                        result.success(true)
                    }
                    "scheduleSupplementReminders" -> {
                        val enabled = call.argument<Boolean>("enabled") ?: true
                        val supplementId = call.argument<String>("supplement_id") ?: ""
                        val name = call.argument<String>("supplement_name") ?: "Thực phẩm bổ sung"
                        val dosage = call.argument<String>("dosage_label") ?: "1 liều theo lịch"
                        scheduleSupplementWork(enabled, supplementId, name, dosage)
                        result.success(true)
                    }
                    "requestNotificationPermission" -> {
                        if (hasNotificationPermission()) {
                            result.success(true)
                        } else {
                            pendingNotifPermissionResult?.success(false)
                            pendingNotifPermissionResult = result
                            ActivityCompat.requestPermissions(
                                this,
                                arrayOf(Manifest.permission.POST_NOTIFICATIONS),
                                REQ_NOTIFICATION_PERMISSION
                            )
                        }
                    }
                    else -> result.notImplemented()
                }
            }

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, REST_TIMER_CHANNEL_NAME)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "requestTimerPermissions" -> {
                        val missing = mutableListOf<String>()
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                            !hasNotificationPermission()
                        ) {
                            missing.add(Manifest.permission.POST_NOTIFICATIONS)
                        }
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q &&
                            !hasActivityRecognitionPermission()
                        ) {
                            missing.add(Manifest.permission.ACTIVITY_RECOGNITION)
                        }
                        if (missing.isEmpty()) {
                            result.success(
                                mapOf(
                                    "notifications" to true,
                                    "activity_recognition" to true,
                                    "all_granted" to true
                                )
                            )
                        } else {
                            pendingTimerPermissionsResult?.success(
                                mapOf(
                                    "notifications" to hasNotificationPermission(),
                                    "activity_recognition" to hasActivityRecognitionPermission(),
                                    "all_granted" to (hasNotificationPermission() && hasActivityRecognitionPermission())
                                )
                            )
                            pendingTimerPermissionsResult = result
                            ActivityCompat.requestPermissions(
                                this,
                                missing.toTypedArray(),
                                REQ_REST_TIMER_PERMISSIONS
                            )
                        }
                    }
                    "start" -> {
                        val seconds = (call.argument<Number>("seconds")?.toInt() ?: 0)
                            .coerceIn(
                                RestTimerForegroundService.MIN_DURATION_SECONDS,
                                RestTimerForegroundService.MAX_DURATION_SECONDS
                            )
                        if (seconds <= 0) {
                            if (RestTimerForegroundService.isRunning()) {
                                sendRestTimerIntent(
                                    RestTimerForegroundService.createSkipIntent(this),
                                    isStart = false
                                )
                            } else {
                                RestTimerForegroundService.cancelOngoingNotification(this)
                            }
                            result.success(true)
                        } else if (!canStartHealthForegroundService()) {
                            result.success(false)
                        } else {
                            val ok = sendRestTimerIntent(
                                RestTimerForegroundService.createStartIntent(this, seconds),
                                isStart = true
                            )
                            result.success(ok)
                        }
                    }
                    "adjust" -> {
                        val delta = call.argument<Number>("delta")?.toInt() ?: 0
                        if (RestTimerForegroundService.isRunning()) {
                            val ok = sendRestTimerIntent(
                                RestTimerForegroundService.createAdjustIntent(this, delta),
                                isStart = false
                            )
                            result.success(ok)
                        } else {
                            RestTimerForegroundService.cancelOngoingNotification(this)
                            result.success(false)
                        }
                    }
                    "skip" -> {
                        if (RestTimerForegroundService.isRunning()) {
                            val ok = sendRestTimerIntent(
                                RestTimerForegroundService.createSkipIntent(this),
                                isStart = false
                            )
                            result.success(ok)
                        } else {
                            RestTimerForegroundService.cancelOngoingNotification(this)
                            result.success(true)
                        }
                    }
                    "getRemaining" -> {
                        result.success(
                            mapOf(
                                "remaining_seconds" to RestTimerForegroundService.currentRemainingSeconds(),
                                "is_running" to RestTimerForegroundService.isRunning()
                            )
                        )
                    }
                    else -> result.notImplemented()
                }
            }

        EventChannel(flutterEngine.dartExecutor.binaryMessenger, REST_TIMER_EVENTS_CHANNEL_NAME)
            .setStreamHandler(object : EventChannel.StreamHandler {
                override fun onListen(arguments: Any?, events: EventChannel.EventSink?) {
                    restTimerEventSink = events
                    RestTimerForegroundService.setListener { event ->
                        mainHandler.post {
                            restTimerEventSink?.success(event)
                        }
                    }
                }

                override fun onCancel(arguments: Any?) {
                    RestTimerForegroundService.setListener(null)
                    restTimerEventSink = null
                }
            })
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        when (requestCode) {
            REQ_NOTIFICATION_PERMISSION -> {
                pendingNotifPermissionResult?.success(hasNotificationPermission())
                pendingNotifPermissionResult = null
            }
            REQ_REST_TIMER_PERMISSIONS -> {
                val notifOk = hasNotificationPermission()
                val actOk = hasActivityRecognitionPermission()
                pendingTimerPermissionsResult?.success(
                    mapOf(
                        "notifications" to notifOk,
                        "activity_recognition" to actOk,
                        "all_granted" to (notifOk && actOk)
                    )
                )
                pendingTimerPermissionsResult = null
            }
        }
    }

    private fun hasNotificationPermission(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
    }

    private fun hasActivityRecognitionPermission(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.Q ||
            ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.ACTIVITY_RECOGNITION
            ) == PackageManager.PERMISSION_GRANTED
    }

    private fun canStartHealthForegroundService(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE ||
            hasActivityRecognitionPermission()
    }

    override fun onDestroy() {
        RestTimerForegroundService.setListener(null)
        restTimerEventSink = null
        pendingNotifPermissionResult = null
        pendingTimerPermissionsResult = null
        super.onDestroy()
    }

    private fun sendRestTimerIntent(intent: Intent, isStart: Boolean): Boolean {
        return try {
            if (isStart && Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(intent)
            } else {
                startService(intent)
            }
            true
        } catch (_: SecurityException) {
            false
        } catch (_: IllegalStateException) {
            false
        }
    }

    private fun scheduleHydrationWork(enabled: Boolean, currentMl: Int, targetMl: Int) {
        val workManager = WorkManager.getInstance(applicationContext)
        if (!enabled) {
            workManager.cancelUniqueWork(HealthReminderWorker.UNIQUE_HYDRATION_WORK)
            return
        }
        val inputData = Data.Builder()
            .putString(HealthReminderWorker.KEY_TASK_TYPE, HealthReminderWorker.TASK_TYPE_HYDRATION)
            .putInt(HealthReminderWorker.KEY_WATER_ML, currentMl)
            .putInt(HealthReminderWorker.KEY_TARGET_WATER_ML, targetMl)
            .build()
        val request = PeriodicWorkRequestBuilder<HealthReminderWorker>(2, TimeUnit.HOURS)
            .setInputData(inputData)
            .build()
        workManager.enqueueUniquePeriodicWork(
            HealthReminderWorker.UNIQUE_HYDRATION_WORK,
            ExistingPeriodicWorkPolicy.UPDATE,
            request
        )
    }

    private fun scheduleSupplementWork(
        enabled: Boolean,
        supplementId: String,
        name: String,
        dosage: String
    ) {
        val workManager = WorkManager.getInstance(applicationContext)
        if (!enabled || supplementId.isBlank()) {
            workManager.cancelUniqueWork(HealthReminderWorker.UNIQUE_SUPPLEMENT_WORK)
            return
        }
        val inputData = Data.Builder()
            .putString(HealthReminderWorker.KEY_TASK_TYPE, HealthReminderWorker.TASK_TYPE_SUPPLEMENT)
            .putString(HealthReminderWorker.KEY_SUPPLEMENT_ID, supplementId)
            .putString(HealthReminderWorker.KEY_SUPPLEMENT_NAME, name)
            .putString(HealthReminderWorker.KEY_DOSAGE_LABEL, dosage)
            .build()
        val request = PeriodicWorkRequestBuilder<HealthReminderWorker>(1, TimeUnit.HOURS)
            .setInputData(inputData)
            .build()
        workManager.enqueueUniquePeriodicWork(
            HealthReminderWorker.UNIQUE_SUPPLEMENT_WORK,
            ExistingPeriodicWorkPolicy.UPDATE,
            request
        )
    }
}
