package com.netspeedpro.app.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.netspeedpro.app.MainActivity
import com.netspeedpro.app.R
import com.netspeedpro.app.core.SpeedEngine
import com.netspeedpro.app.core.SettingsStore
import com.netspeedpro.app.core.Units
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/**
 * 前台服务承载测速任务：Android 10+ 后台执行限制下，只有前台服务能持续跑网络任务。
 * 通知栏实时显示当前阶段与速度，测速结束后自动发送完成通知。
 */
class SpeedTestService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val CHANNEL = "netspeedpro_status"
    private val CHANNEL_DONE = "netspeedpro_done"
    private val NOTI_ID = 1001
    private val DONE_ID = 1002

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        createChannels()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                SpeedEngine.stop()
                stopForeground(STOP_FOREGROUND_REMOVE)
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_START -> {
                startForeground(NOTI_ID, buildOngoing("准备中", "正在初始化测速…"))
                val cfg = SettingsStore.load(this)
                SpeedEngine.start(this, cfg) { result ->
                    val text = if (result.cancelled) {
                        "测速已停止"
                    } else {
                        "下载 ${Units.fmtSpeed(result.dlAvg, Units.MBPS)} Mbps · " +
                            "上传 ${Units.fmtSpeed(result.ulAvg, Units.MBPS)} Mbps · " +
                            "Ping ${result.ping} ms"
                    }
                    notifyDone(text)
                    stopForeground(STOP_FOREGROUND_REMOVE)
                    stopSelf()
                }
                scope.launch { ticker() }
                return START_NOT_STICKY
            }
        }
        return START_NOT_STICKY
    }

    private suspend fun ticker() {
        while (SpeedEngine.isRunning()) {
            val st = SpeedEngine.state.value
            val title = when {
                st.paused -> "已暂停"
                st.phase.isNotBlank() -> st.phase
                else -> "测速中"
            }
            val body = if (st.phase == "上传测速") {
                "上传 ${Units.fmtSpeed(st.upBps, st.unit)} ${st.unit}"
            } else {
                "下载 ${Units.fmtSpeed(st.downBps, st.unit)} ${st.unit} · ${st.threads} 线程"
            }
            val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
            runCatching { nm.notify(NOTI_ID, buildOngoing(title, body)) }
            delay(1000)
        }
    }

    private fun buildOngoing(title: String, body: String): Notification {
        val pi = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val stop = PendingIntent.getService(
            this, 1, Intent(this, SpeedTestService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL)
            .setContentTitle("NET SPEED PRO · $title")
            .setContentText(body)
            .setSmallIcon(R.drawable.ic_stat_speed)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(pi)
            .addAction(0, "停止", stop)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .build()
    }

    private fun notifyDone(text: String) {
        val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        val pi = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val n = NotificationCompat.Builder(this, CHANNEL_DONE)
            .setContentTitle("测速完成")
            .setContentText(text)
            .setSmallIcon(R.drawable.ic_stat_speed)
            .setAutoCancel(true)
            .setContentIntent(pi)
            .setPriority(NotificationCompat.PRIORITY_DEFAULT)
            .build()
        runCatching { nm.notify(DONE_ID, n) }
    }

    private fun createChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL, "测速状态", NotificationManager.IMPORTANCE_LOW).apply {
                    description = "显示正在进行的网络测速状态"
                }
            )
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_DONE, "测速完成", NotificationManager.IMPORTANCE_DEFAULT).apply {
                    description = "测速结束后的结果提醒"
                }
            )
        }
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    companion object {
        const val ACTION_START = "com.netspeedpro.app.START"
        const val ACTION_STOP = "com.netspeedpro.app.STOP"

        fun start(ctx: Context) {
            val i = Intent(ctx, SpeedTestService::class.java).setAction(ACTION_START)
            ctx.startForegroundService(i)
        }
    }
}