// [OWNER: M2] Android Foreground Service (FOREGROUND_SERVICE_HEALTH) cho Smart Rest Timer (T-M2-13)
package com.vigorai.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.drawable.Icon
import android.media.AudioAttributes
import android.media.RingtoneManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import java.util.Locale

class RestTimerForegroundService : Service() {
    fun interface TimerListener {
        fun onEvent(event: Map<String, Any>)
    }

    companion object {
        const val CHANNEL_ONGOING_ID = "vigorai_rest_timer"
        const val CHANNEL_DONE_ID = "vigorai_rest_timer_done"
        const val NOTIF_ONGOING_ID = 3001
        const val NOTIF_DONE_ID = 3002

        const val ACTION_START = "com.vigorai.app.REST_TIMER_START"
        const val ACTION_ADJUST = "com.vigorai.app.REST_TIMER_ADJUST"
        const val ACTION_SKIP = "com.vigorai.app.REST_TIMER_SKIP"

        const val EXTRA_SECONDS = "seconds"
        const val EXTRA_DELTA = "delta"

        const val MIN_DURATION_SECONDS = 0
        const val MAX_DURATION_SECONDS = 600

        private const val REQ_CODE_CONTENT = 3100
        private const val REQ_CODE_MINUS_15 = 3101
        private const val REQ_CODE_PLUS_15 = 3102
        private const val REQ_CODE_SKIP = 3103

        @Volatile
        private var endElapsedRealtimeMs: Long = 0L

        @Volatile
        private var running: Boolean = false

        @Volatile
        private var listener: TimerListener? = null

        fun currentRemainingSeconds(): Int {
            if (!running) return 0
            val remainingMs = endElapsedRealtimeMs - SystemClock.elapsedRealtime()
            if (remainingMs <= 0L) return 0
            return ((remainingMs + 999L) / 1000L)
                .toInt()
                .coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
        }

        fun isRunning(): Boolean = running && endElapsedRealtimeMs > SystemClock.elapsedRealtime()

        fun setListener(newListener: TimerListener?) {
            listener = newListener
        }

        fun createStartIntent(context: Context, seconds: Int): Intent =
            Intent(context, RestTimerForegroundService::class.java).apply {
                action = ACTION_START
                putExtra(EXTRA_SECONDS, seconds.coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS))
            }

        fun createAdjustIntent(context: Context, delta: Int): Intent =
            Intent(context, RestTimerForegroundService::class.java).apply {
                action = ACTION_ADJUST
                putExtra(EXTRA_DELTA, delta)
            }

        fun createSkipIntent(context: Context): Intent =
            Intent(context, RestTimerForegroundService::class.java).apply {
                action = ACTION_SKIP
            }

        fun cancelOngoingNotification(context: Context) {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager
            nm?.cancel(NOTIF_ONGOING_ID)
        }

        private fun emitEvent(remainingSeconds: Int, isRunning: Boolean, completed: Boolean) {
            val payload = mapOf<String, Any>(
                "remaining_seconds" to remainingSeconds,
                "is_running" to isRunning,
                "completed" to completed
            )
            listener?.onEvent(payload)
        }
    }

    private val mainHandler = Handler(Looper.getMainLooper())
    private var notificationManager: NotificationManager? = null

    private val tickRunnable = object : Runnable {
        override fun run() {
            if (!running) return
            val remainingMs = endElapsedRealtimeMs - SystemClock.elapsedRealtime()
            if (remainingMs <= 0L) {
                completeTimer()
                return
            }
            val remainingSec = ((remainingMs + 999L) / 1000L)
                .toInt()
                .coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
            updateOngoingNotification(remainingSec)
            emitEvent(remainingSeconds = remainingSec, isRunning = true, completed = false)

            val delayMs = ((remainingMs - 1L) % 1000L) + 1L
            mainHandler.postDelayed(this, delayMs)
        }
    }

    override fun onCreate() {
        super.onCreate()
        notificationManager = getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager
        ensureNotificationChannels()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent == null) {
            stopWithoutCompletion()
            return START_NOT_STICKY
        }

        when (intent.action) {
            ACTION_START -> {
                val seconds = intent.getIntExtra(EXTRA_SECONDS, 0)
                    .coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
                if (seconds <= 0) {
                    stopWithoutCompletion()
                    return START_NOT_STICKY
                }
                startCountdown(seconds)
            }
            ACTION_ADJUST -> {
                val delta = intent.getIntExtra(EXTRA_DELTA, 0)
                adjustCountdown(delta)
            }
            ACTION_SKIP -> {
                stopWithoutCompletion()
            }
            else -> {
                if (!running) {
                    stopWithoutCompletion()
                }
            }
        }
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        mainHandler.removeCallbacks(tickRunnable)
        running = false
        endElapsedRealtimeMs = 0L
        super.onDestroy()
    }

    private fun startCountdown(seconds: Int) {
        mainHandler.removeCallbacks(tickRunnable)
        notificationManager?.cancel(NOTIF_DONE_ID)

        val clamped = seconds.coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
        endElapsedRealtimeMs = SystemClock.elapsedRealtime() + clamped * 1000L
        running = true

        val notification = buildOngoingNotification(clamped)
        if (!startForegroundCompat(notification)) {
            emitEvent(remainingSeconds = 0, isRunning = false, completed = false)
            return
        }
        emitEvent(remainingSeconds = clamped, isRunning = true, completed = false)
        mainHandler.postDelayed(tickRunnable, 1000L)
    }

    private fun adjustCountdown(delta: Int) {
        if (!running) {
            stopWithoutCompletion()
            return
        }
        val maxMs = MAX_DURATION_SECONDS * 1000L
        val newRemainingMs = (endElapsedRealtimeMs - SystemClock.elapsedRealtime() + delta * 1000L)
            .coerceIn(0L, maxMs)
        if (newRemainingMs <= 0L) {
            stopWithoutCompletion()
            return
        }

        mainHandler.removeCallbacks(tickRunnable)
        endElapsedRealtimeMs = SystemClock.elapsedRealtime() + newRemainingMs
        val remainingSec = ((newRemainingMs + 999L) / 1000L)
            .toInt()
            .coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
        updateOngoingNotification(remainingSec)
        emitEvent(remainingSeconds = remainingSec, isRunning = true, completed = false)

        val delayMs = ((newRemainingMs - 1L) % 1000L) + 1L
        mainHandler.postDelayed(tickRunnable, delayMs)
    }

    private fun completeTimer() {
        mainHandler.removeCallbacks(tickRunnable)
        running = false
        endElapsedRealtimeMs = 0L

        postCompletionNotification()
        emitEvent(remainingSeconds = 0, isRunning = false, completed = true)
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun stopWithoutCompletion() {
        mainHandler.removeCallbacks(tickRunnable)
        running = false
        endElapsedRealtimeMs = 0L

        notificationManager?.cancel(NOTIF_ONGOING_ID)
        emitEvent(remainingSeconds = 0, isRunning = false, completed = false)
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun startForegroundCompat(notification: Notification): Boolean {
        return try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                startForeground(
                    NOTIF_ONGOING_ID,
                    notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_HEALTH
                )
            } else {
                startForeground(NOTIF_ONGOING_ID, notification)
            }
            true
        } catch (_: SecurityException) {
            running = false
            endElapsedRealtimeMs = 0L
            stopSelf()
            false
        } catch (_: IllegalStateException) {
            running = false
            endElapsedRealtimeMs = 0L
            stopSelf()
            false
        }
    }

    private fun ensureNotificationChannels() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val nm = notificationManager ?: return

        val ongoingChannel = NotificationChannel(
            CHANNEL_ONGOING_ID,
            "Đồng hồ nghỉ giữa hiệp VigorAI",
            NotificationManager.IMPORTANCE_LOW
        ).apply {
            description = "Hiển thị đếm ngược nghỉ giữa hiệp trực tiếp khi tập luyện"
            setSound(null, null)
            enableVibration(false)
            setShowBadge(false)
        }

        val doneSoundUri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
        val doneAudioAttributes = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        val doneChannel = NotificationChannel(
            CHANNEL_DONE_ID,
            "Hoàn tất nghỉ giữa hiệp VigorAI",
            NotificationManager.IMPORTANCE_HIGH
        ).apply {
            description = "Chuông/rung báo khi hết giờ nghỉ giữa hiệp"
            setSound(doneSoundUri, doneAudioAttributes)
            enableVibration(true)
            vibrationPattern = longArrayOf(0L, 250L, 150L, 250L)
        }

        nm.createNotificationChannel(ongoingChannel)
        nm.createNotificationChannel(doneChannel)
    }

    private fun updateOngoingNotification(remainingSeconds: Int) {
        if (!HealthNotificationHelper.canPostNotifications(this)) return
        val nm = notificationManager ?: return
        try {
            nm.notify(NOTIF_ONGOING_ID, buildOngoingNotification(remainingSeconds))
        } catch (_: SecurityException) {
        }
    }

    private fun buildOngoingNotification(remainingSeconds: Int): Notification {
        val pendingFlags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE

        val openAppIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val contentPendingIntent = PendingIntent.getActivity(
            this,
            REQ_CODE_CONTENT,
            openAppIntent,
            pendingFlags
        )

        val minus15Intent = Intent(this, RestTimerActionReceiver::class.java).apply {
            action = RestTimerActionReceiver.ACTION_ADJUST_REST
            putExtra(RestTimerActionReceiver.EXTRA_DELTA, -15)
        }
        val minus15PendingIntent = PendingIntent.getBroadcast(
            this,
            REQ_CODE_MINUS_15,
            minus15Intent,
            pendingFlags
        )

        val plus15Intent = Intent(this, RestTimerActionReceiver::class.java).apply {
            action = RestTimerActionReceiver.ACTION_ADJUST_REST
            putExtra(RestTimerActionReceiver.EXTRA_DELTA, 15)
        }
        val plus15PendingIntent = PendingIntent.getBroadcast(
            this,
            REQ_CODE_PLUS_15,
            plus15Intent,
            pendingFlags
        )

        val skipIntent = Intent(this, RestTimerActionReceiver::class.java).apply {
            action = RestTimerActionReceiver.ACTION_SKIP_REST
        }
        val skipPendingIntent = PendingIntent.getBroadcast(
            this,
            REQ_CODE_SKIP,
            skipIntent,
            pendingFlags
        )

        val builder = Notification.Builder(this, CHANNEL_ONGOING_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle("VigorAI · Nghỉ giữa hiệp")
            .setContentText("Còn lại ${formatDuration(remainingSeconds)}")
            .setContentIntent(contentPendingIntent)
            .setOnlyAlertOnce(true)
            .setOngoing(true)
            .setShowWhen(false)
            .setCategory(Notification.CATEGORY_PROGRESS)
            .setVisibility(Notification.VISIBILITY_PUBLIC)

        val actionIcon = Icon.createWithResource(this, android.R.drawable.ic_menu_recent_history)
        builder.addAction(
            Notification.Action.Builder(actionIcon, "-15s", minus15PendingIntent).build()
        )
        builder.addAction(
            Notification.Action.Builder(actionIcon, "+15s", plus15PendingIntent).build()
        )
        builder.addAction(
            Notification.Action.Builder(
                Icon.createWithResource(this, android.R.drawable.ic_menu_close_clear_cancel),
                "Bỏ qua",
                skipPendingIntent
            ).build()
        )

        return builder.build()
    }

    private fun postCompletionNotification() {
        if (!HealthNotificationHelper.canPostNotifications(this)) return
        val nm = notificationManager ?: return

        val openAppIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val contentPendingIntent = PendingIntent.getActivity(
            this,
            REQ_CODE_CONTENT,
            openAppIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val notification = Notification.Builder(this, CHANNEL_DONE_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
            .setContentTitle("VigorAI · Hết giờ nghỉ!")
            .setContentText("Sẵn sàng vào hiệp tiếp theo.")
            .setContentIntent(contentPendingIntent)
            .setAutoCancel(true)
            .setCategory(Notification.CATEGORY_REMINDER)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .build()

        try {
            nm.notify(NOTIF_DONE_ID, notification)
        } catch (_: SecurityException) {
        }
    }

    private fun formatDuration(totalSeconds: Int): String {
        val safe = totalSeconds.coerceIn(MIN_DURATION_SECONDS, MAX_DURATION_SECONDS)
        val minutes = safe / 60
        val seconds = safe % 60
        return String.format(Locale.US, "%02d:%02d", minutes, seconds)
    }
}
