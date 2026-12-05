package com.netspeedpro.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.List
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.netspeedpro.app.core.HistoryDb
import com.netspeedpro.app.core.SettingsStore
import com.netspeedpro.app.core.SpeedEngine
import com.netspeedpro.app.core.TestConfig
import com.netspeedpro.app.core.TestResult
import com.netspeedpro.app.service.SpeedTestService
import com.netspeedpro.app.ui.DashboardScreen
import com.netspeedpro.app.ui.HistoryScreen
import com.netspeedpro.app.ui.SettingsScreen
import com.netspeedpro.app.ui.ThreadsScreen
import com.netspeedpro.app.ui.theme.NspColors
import com.netspeedpro.app.ui.theme.NspTheme

class MainActivity : ComponentActivity() {

    private val notifPerm = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            notifPerm.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        setContent { NspTheme { AppRoot() } }
    }
}

private enum class Tab { Speed, Threads, History, Settings }

@Composable
private fun AppRoot() {
    val ctx = LocalContext.current
    val st by SpeedEngine.state.collectAsState()
    var tab by remember { mutableStateOf(Tab.Speed) }
    var cfg by remember { mutableStateOf(SettingsStore.load(ctx)) }
    var history by remember { mutableStateOf<List<TestResult>>(emptyList()) }
    var refresh by remember { mutableIntStateOf(0) }

    LaunchedEffect(Unit) {
        SpeedEngine.primeNetInfo(ctx)
        SpeedEngine.setUnit(cfg.unit)
        SpeedEngine.setThreads(cfg.threads)
    }

    LaunchedEffect(refresh, st.running, st.result) {
        history = runCatching { HistoryDb.list(ctx, 200) }.getOrDefault(emptyList())
        SpeedEngine.primeNetInfo(ctx)
    }

    Scaffold(
        containerColor = NspColors.Bg,
        bottomBar = {
            NavigationBar(containerColor = NspColors.Panel, tonalElevation = 0.dp) {
                NavItem("测速", Icons.Filled.PlayArrow, tab == Tab.Speed) { tab = Tab.Speed }
                NavItem("线程", Icons.Filled.List, tab == Tab.Threads) { tab = Tab.Threads }
                NavItem("历史", Icons.Filled.Home, tab == Tab.History) { tab = Tab.History }
                NavItem("设置", Icons.Filled.Settings, tab == Tab.Settings) { tab = Tab.Settings }
            }
        }
    ) { pad ->
        Box(Modifier.fillMaxSize().padding(pad)) {
            when (tab) {
                Tab.Speed -> DashboardScreen(
                    st = st,
                    onStart = {
                        val c = SettingsStore.load(ctx)
                        cfg = c
                        SpeedEngine.setUnit(c.unit)
                        SpeedTestService.start(ctx)
                    },
                    onPause = { SpeedEngine.pause() },
                    onResume = { SpeedEngine.resume() },
                    onStop = { SpeedEngine.stop() },
                    onThreads = {
                        SpeedEngine.setThreads(it)
                        cfg = cfg.copy(threads = it, autoThreads = false)
                        SettingsStore.save(ctx, cfg)
                    },
                    onUnit = {
                        SpeedEngine.setUnit(it)
                        cfg = cfg.copy(unit = it)
                        SettingsStore.save(ctx, cfg)
                    }
                )

                Tab.Threads -> ThreadsScreen(st)

                Tab.History -> HistoryScreen(
                    rows = history,
                    unit = st.unit,
                    onClear = {
                        HistoryDb.clear(ctx)
                        refresh++
                    },
                    onExport = {
                        val csv = HistoryDb.toCsv(history)
                        val i = Intent(Intent.ACTION_SEND).apply {
                            type = "text/plain"
                            putExtra(Intent.EXTRA_SUBJECT, "NET SPEED PRO 测速历史")
                            putExtra(Intent.EXTRA_TEXT, csv)
                        }
                        ctx.startActivity(Intent.createChooser(i, "分享测速历史"))
                    }
                )

                Tab.Settings -> SettingsScreen(cfg) { newCfg ->
                    val safe: TestConfig = newCfg
                    cfg = safe
                    SettingsStore.save(ctx, safe)
                    SpeedEngine.setUnit(safe.unit)
                    SpeedEngine.setThreads(safe.threads)
                }
            }
        }
    }
}

@Composable
private fun RowScope.NavItem(label: String, icon: androidx.compose.ui.graphics.vector.ImageVector, sel: Boolean, onClick: () -> Unit) {
    NavigationBarItem(
        selected = sel,
        onClick = onClick,
        icon = { Icon(icon, contentDescription = label) },
        label = { Text(label, fontSize = 10.sp) },
        colors = NavigationBarItemDefaults.colors(
            selectedIconColor = NspColors.Cyan,
            selectedTextColor = NspColors.Cyan,
            unselectedIconColor = NspColors.Dim,
            unselectedTextColor = NspColors.Dim,
            indicatorColor = NspColors.Cyan.copy(alpha = 0.12f)
        )
    )
}
