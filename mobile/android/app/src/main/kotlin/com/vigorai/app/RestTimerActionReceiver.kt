// [OWNER: M2] BroadcastReceiver xu ly cac nut -15s, +15s, Bo qua tren Notification Rest Timer (T-M2-13)
package com.vigorai.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build

class RestTimerActionReceiver : BroadcastReceiver() {
    companion object {
        const val ACTION_ADJUST_REST = "com.vigorai.app.ACTION_ADJUST_REST"
        const val ACTION_SKIP_REST = "com.vigorai.app.ACTION_SKIP_REST"
        const val EXTRA_DELTA = "delta"
    }

    override fun onReceive(context: Context, intent: Intent) {
        val serviceIntent = when (intent.action) {
            ACTION_ADJUST_REST -> {
                if (!RestTimerForegroundService.isRunning()) {
                    RestTimerForegroundService.cancelOngoingNotification(context)
                    return
                }
                val delta = intent.getIntExtra(EXTRA_DELTA, 0)
                RestTimerForegroundService.createAdjustIntent(context, delta)
            }
            ACTION_SKIP_REST -> {
                if (!RestTimerForegroundService.isRunning()) {
                    RestTimerForegroundService.cancelOngoingNotification(context)
                    return
                }
                RestTimerForegroundService.createSkipIntent(context)
            }
            else -> return
        }

        try {
            context.startService(serviceIntent)
        } catch (_: IllegalStateException) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                try {
                    context.startForegroundService(serviceIntent)
                } catch (_: SecurityException) {
                } catch (_: IllegalStateException) {
                }
            }
        } catch (_: SecurityException) {
        }
    }
}
