package com.netspeedpro.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.netspeedpro.app.core.TestConfig
import com.netspeedpro.app.core.Units
import com.netspeedpro.app.ui.theme.NspColors
import com.netspeedpro.app.ui.theme.NspThemeMode

@Composable
fun SettingsScreen(
    cfg: TestConfig,
    themeMode: String = NspThemeMode.SYSTEM,
    onThemeMode: (String) -> Unit = {},
    onSave: (TestConfig) -> Unit
) {
    var url by remember(cfg) { mutableStateOf(cfg.url) }
    var dlUrl by remember(cfg) { mutableStateOf(cfg.downloadUrl) }
    var ulUrl by remember(cfg) { mutableStateOf(cfg.uploadUrl) }
    var threads by remember(cfg) { mutableStateOf(cfg.threads.toString()) }
    var duration by remember(cfg) { mutableStateOf(cfg.durationSec.toString()) }
    var cap by remember(cfg) { mutableStateOf(cfg.capMb.toString()) }
    var auto by remember(cfg) { mutableStateOf(cfg.autoThreads) }
    var unit by remember(cfg) { mutableStateOf(cfg.unit) }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp)
    ) {
        Spacer(Modifier.height(10.dp))
        Text("设置", fontSize = 16.sp, fontWeight = FontWeight.Bold, color = NspColors.Text)
        Text("参数与 Windows 版一致，测速结果采用相同单位与计算标准", fontSize = 10.sp, color = NspColors.Dim)
        Spacer(Modifier.height(12.dp))

        Field("测速地址（自动跟随 302 重定向）", url) { url = it }
        Spacer(Modifier.height(10.dp))
        Field("自定义下载地址（留空使用上面的地址）", dlUrl) { dlUrl = it }
        Spacer(Modifier.height(10.dp))
        Field("上传接口", ulUrl) { ulUrl = it }

        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Box2(Modifier.weight(1f)) {
                Field("线程数 1-64", threads, KeyboardType.Number) { threads = it.filter { c -> c.isDigit() } }
            }
            Box2(Modifier.weight(1f)) {
                Field("单阶段时长(秒)", duration, KeyboardType.Number) { duration = it.filter { c -> c.isDigit() } }
            }
            Box2(Modifier.weight(1f)) {
                Field("下载上限(MB)", cap, KeyboardType.Number) { cap = it.filter { c -> c.isDigit() } }
            }
        }

        Spacer(Modifier.height(14.dp))
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("自动线程优化", fontSize = 12.sp, color = NspColors.Text)
                Text("按握手延迟自动选择 4/8/16 线程", fontSize = 9.sp, color = NspColors.Dim)
            }
            Switch(
                checked = auto,
                onCheckedChange = { auto = it },
                colors = SwitchDefaults.colors(checkedThumbColor = NspColors.Cyan)
            )
        }

        Spacer(Modifier.height(14.dp))
        Text("显示单位", fontSize = 10.sp, color = NspColors.Dim)
        Spacer(Modifier.height(6.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf(Units.MBPS, Units.MBs, Units.KBs).forEach { u ->
                val sel = unit == u
                Button(
                    onClick = { unit = u },
                    shape = RoundedCornerShape(8.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (sel) NspColors.Cyan.copy(alpha = 0.18f) else NspColors.Panel2,
                        contentColor = if (sel) NspColors.Cyan else NspColors.Dim
                    )
                ) { Text(u, fontSize = 11.sp) }
            }
        }

        Spacer(Modifier.height(16.dp))
        Text("外观主题", fontSize = 10.sp, color = NspColors.Dim)
        Text("跟随系统时，随 Android 深色/浅色自动切换", fontSize = 9.sp, color = NspColors.Dim)
        Spacer(Modifier.height(6.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf(
                NspThemeMode.SYSTEM to "跟随系统",
                NspThemeMode.LIGHT to "浅色",
                NspThemeMode.DARK to "深色"
            ).forEach { (mode, label) ->
                val sel = themeMode == mode
                Button(
                    onClick = { onThemeMode(mode) },
                    shape = RoundedCornerShape(8.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (sel) NspColors.Cyan.copy(alpha = 0.18f) else NspColors.Panel2,
                        contentColor = if (sel) NspColors.Cyan else NspColors.Dim
                    )
                ) { Text(label, fontSize = 11.sp) }
            }
        }

        Spacer(Modifier.height(16.dp))
        Button(
            onClick = {
                onSave(
                    cfg.copy(
                        url = url.trim(),
                        downloadUrl = dlUrl.trim(),
                        uploadUrl = ulUrl.trim(),
                        threads = (threads.toIntOrNull() ?: 8).coerceIn(1, 64),
                        durationSec = (duration.toIntOrNull() ?: 10).coerceIn(3, 60),
                        capMb = (cap.toIntOrNull() ?: 200).coerceIn(20, 2048),
                        autoThreads = auto,
                        unit = unit
                    )
                )
            },
            modifier = Modifier
                .fillMaxWidth()
                .height(46.dp),
            shape = RoundedCornerShape(10.dp),
            colors = ButtonDefaults.buttonColors(
                containerColor = NspColors.Cyan,
                contentColor = NspColors.OnAccent
            )
        ) { Text("保存设置", fontSize = 14.sp, fontWeight = FontWeight.Bold) }

        Spacer(Modifier.height(16.dp))
        PanelCard(Modifier.fillMaxWidth()) {
            Column {
                Text("关于", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text)
                Spacer(Modifier.height(4.dp))
                Text("NET SPEED PRO 1.0 · Android", fontSize = 10.sp, color = NspColors.Dim)
                Text("多线程真实网络测速（下载/上传/延迟/抖动/丢包），测速算法与 Windows、iOS 版统一。", fontSize = 10.sp, color = NspColors.Dim)
                Text("数据全部来自真实网络传输，不含任何模拟数据。", fontSize = 10.sp, color = NspColors.Good)
                Spacer(Modifier.height(4.dp))
                Text("后台测速依赖前台服务，Android 系统可能限制长时间后台运行。", fontSize = 9.sp, color = NspColors.Dim)
            }
        }
        Spacer(Modifier.height(20.dp))
    }
}

@Composable
private fun Box2(modifier: Modifier, content: @Composable () -> Unit) {
    Column(modifier) { content() }
}

@Composable
private fun Field(
    label: String,
    value: String,
    keyboard: KeyboardType = KeyboardType.Text,
    onChange: (String) -> Unit
) {
    OutlinedTextField(
        value = value,
        onValueChange = onChange,
        label = { Text(label, fontSize = 10.sp) },
        singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = keyboard),
        colors = OutlinedTextFieldDefaults.colors(
            focusedBorderColor = NspColors.Cyan,
            unfocusedBorderColor = NspColors.Line,
            focusedTextColor = NspColors.Text,
            unfocusedTextColor = NspColors.Text,
            focusedLabelColor = NspColors.Cyan,
            unfocusedLabelColor = NspColors.Dim
        ),
        modifier = Modifier.fillMaxWidth()
    )
}