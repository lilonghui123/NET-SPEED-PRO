package com.netspeedpro.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import com.netspeedpro.app.core.SpeedUiState
import com.netspeedpro.app.core.StressConfig
import com.netspeedpro.app.core.Units
import com.netspeedpro.app.ui.theme.NspColors

/**
 * 压力测试页：数据量上限按固定 GB、时长上限按固定秒，两者都能选档位或手填。
 * 与普通测速完全独立的入口，参数不复用设置页里 3–60 秒 / 20–2048 MB 的限制。
 */
@Composable
fun StressScreen(
    st: SpeedUiState,
    cfg: StressConfig,
    onConfig: (StressConfig) -> Unit,
    onStart: () -> Unit,
    onStop: () -> Unit
) {
    var capText by remember(cfg.capGb) { mutableStateOf(fmtGb(cfg.capGb)) }
    var secText by remember(cfg.durationSec) { mutableStateOf(cfg.durationSec.toString()) }
    var direction by remember(cfg.direction) { mutableStateOf(cfg.direction) }
    var threads by remember(cfg.threads) { mutableStateOf(cfg.threads) }

    val running = st.running && st.stressMode
    val up = direction == StressConfig.DIR_UP
    val accent = if (up) NspColors.Blue else NspColors.Cyan

    fun commit(): StressConfig {
        val gb = capText.toDoubleOrNull() ?: cfg.capGb
        val sec = secText.toIntOrNull() ?: cfg.durationSec
        return StressConfig(
            capGb = gb.coerceIn(StressConfig.MIN_CAP_GB, StressConfig.MAX_CAP_GB),
            durationSec = sec.coerceIn(StressConfig.MIN_SEC, StressConfig.MAX_SEC),
            threads = threads,
            direction = direction
        )
    }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp)
    ) {
        Spacer(Modifier.height(8.dp))
        Text("压力测试", fontSize = 17.sp, fontWeight = FontWeight.Bold, color = NspColors.Text)
        Text(
            "持续真实流量压测 · 数据量上限与时长上限先到即停",
            fontSize = 10.sp, color = NspColors.Dim
        )
        Spacer(Modifier.height(12.dp))

        // ---------- 方向 ----------
        PanelCard(Modifier.fillMaxWidth()) {
            Column {
                Text("压测方向", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text)
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf(
                        StressConfig.DIR_DOWN to "下载压力",
                        StressConfig.DIR_UP to "上传压力"
                    ).forEach { (dir, label) ->
                        val sel = direction == dir
                        Button(
                            onClick = { if (!running) direction = dir },
                            enabled = !running,
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(8.dp),
                            colors = ButtonDefaults.buttonColors(
                                containerColor = if (sel) accent.copy(alpha = 0.18f) else NspColors.Panel2,
                                contentColor = if (sel) accent else NspColors.Dim
                            )
                        ) { Text(label, fontSize = 12.sp) }
                    }
                }
                Spacer(Modifier.height(6.dp))
                Text(
                    if (up) "持续向上传接口灌数据，考验上行带宽与稳定性"
                    else "持续从测速源拉数据，考验下行带宽与稳定性",
                    fontSize = 9.sp, color = NspColors.Dim
                )
            }
        }

        Spacer(Modifier.height(10.dp))

        // ---------- 数据量上限 ----------
        PanelCard(Modifier.fillMaxWidth()) {
            Column {
                Text("数据量上限", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text)
                Text(
                    "达到该字节数即结束 · 可自定义 ${fmtGb(StressConfig.MIN_CAP_GB)}–${StressConfig.MAX_CAP_GB.toInt()} GB",
                    fontSize = 9.sp, color = NspColors.Dim
                )
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    StressConfig.CAP_PRESETS.forEach { gb ->
                        val sel = capText.toDoubleOrNull() == gb
                        PresetChip(
                            label = "${gb.toInt()} GB",
                            selected = sel,
                            enabled = !running,
                            modifier = Modifier.weight(1f)
                        ) {
                            capText = fmtGb(gb)
                            onConfig(commit().copy(capGb = gb))
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))
                NumField("自定义数据量（GB，支持小数）", capText, decimal = true, enabled = !running) { v ->
                    capText = v
                }
                if (running && st.stressCapBytes > 0) {
                    Spacer(Modifier.height(8.dp))
                    val byteProg = (st.bytes.toDouble() / st.stressCapBytes).coerceIn(0.0, 1.0)
                    ProgressRow(
                        label = "已传输 ${Units.fmtBytes(st.bytes)} / ${Units.fmtBytes(st.stressCapBytes)}",
                        progress = byteProg,
                        color = accent
                    )
                }
            }
        }

        Spacer(Modifier.height(10.dp))

        // ---------- 时长上限 ----------
        PanelCard(Modifier.fillMaxWidth()) {
            Column {
                Text("时长上限", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text)
                Text(
                    "达到该秒数即结束 · 可自定义 ${StressConfig.MIN_SEC}–${StressConfig.MAX_SEC} 秒",
                    fontSize = 9.sp, color = NspColors.Dim
                )
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    StressConfig.SEC_PRESETS.forEach { sec ->
                        val sel = secText.toIntOrNull() == sec
                        PresetChip(
                            label = fmtSec(sec),
                            selected = sel,
                            enabled = !running,
                            modifier = Modifier.weight(1f)
                        ) {
                            secText = sec.toString()
                            onConfig(commit().copy(durationSec = sec))
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))
                NumField("自定义时长（秒）", secText, decimal = false, enabled = !running) { v ->
                    secText = v
                }
                if (running && st.stressTargetSec > 0) {
                    Spacer(Modifier.height(8.dp))
                    val timeProg = (st.stressElapsed / st.stressTargetSec).coerceIn(0.0, 1.0)
                    ProgressRow(
                        label = "已用时 ${st.stressElapsed.toInt()} s / ${st.stressTargetSec} s",
                        progress = timeProg,
                        color = NspColors.Warn
                    )
                }
            }
        }

        Spacer(Modifier.height(10.dp))

        // ---------- 线程 ----------
        PanelCard(Modifier.fillMaxWidth()) {
            Column {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("并发线程", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text)
                    Spacer(Modifier.weight(1f))
                    Text("$threads", fontSize = 12.sp, color = accent, fontWeight = FontWeight.Bold)
                }
                Spacer(Modifier.height(8.dp))
                ThreadChips(current = threads, enabled = !running) { n ->
                    threads = n
                }
            }
        }

        Spacer(Modifier.height(12.dp))

        // ---------- 实时 ----------
        if (running || st.stressMode) {
            PanelCard(Modifier.fillMaxWidth()) {
                Column {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            if (running) st.phase else st.phase,
                            fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text
                        )
                        Spacer(Modifier.weight(1f))
                        Text(
                            "${(st.progress * 100).toInt()}%",
                            fontSize = 12.sp, color = accent, fontWeight = FontWeight.Bold
                        )
                    }
                    Spacer(Modifier.height(8.dp))
                    ProgressRow(
                        label = if (up) "上传进度" else "下载进度",
                        progress = st.progress.toDouble(),
                        color = accent
                    )
                    Spacer(Modifier.height(10.dp))
                    Row(Modifier.fillMaxWidth()) {
                        Metric(
                            "实时",
                            Units.fmtSpeed(if (up) st.upBps else st.downBps, st.unit),
                            st.unit,
                            accent,
                            Modifier.weight(1f)
                        )
                        Metric(
                            "平均",
                            Units.fmtSpeed(if (up) st.avgUp else st.avgDown, st.unit),
                            st.unit,
                            NspColors.Text,
                            Modifier.weight(1f)
                        )
                        Metric(
                            "峰值",
                            Units.fmtSpeed(if (up) st.maxUp else st.maxDown, st.unit),
                            st.unit,
                            NspColors.Dim,
                            Modifier.weight(1f)
                        )
                    }
                    Spacer(Modifier.height(8.dp))
                    Sparkline(
                        samples = if (up) st.upSamples else st.downSamples,
                        color = accent,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(56.dp)
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(st.message, fontSize = 9.sp, color = NspColors.Dim)
                }
            }
            Spacer(Modifier.height(10.dp))
        }

        // ---------- 结果 ----------
        val r = st.result
        if (!running && r != null && r.kind == "stress") {
            ResultCard(r, st.unit)
            Spacer(Modifier.height(10.dp))
        }

        // ---------- 开始/停止 ----------
        if (running) {
            Button(
                onClick = onStop,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(48.dp),
                shape = RoundedCornerShape(10.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = NspColors.Bad,
                    contentColor = Color.White
                )
            ) { Text("停止压测", fontSize = 14.sp, fontWeight = FontWeight.Bold) }
        } else {
            Button(
                onClick = {
                    onConfig(commit())
                    onStart()
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(48.dp),
                shape = RoundedCornerShape(10.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = accent,
                    contentColor = NspColors.OnAccent
                )
            ) {
                Text(
                    "开始压测 · ${fmtGb(commit().capGb)} GB / ${commit().durationSec} s",
                    fontSize = 14.sp, fontWeight = FontWeight.Bold
                )
            }
        }

        Spacer(Modifier.height(10.dp))
        Text(
            "提示：压测会长时间占满带宽，1 GB ≈ 8 Gb 流量；移动网络请留意套餐用量。",
            fontSize = 9.sp, color = NspColors.Dim
        )
        Spacer(Modifier.height(18.dp))
    }
}

@Composable
private fun PresetChip(
    label: String,
    selected: Boolean,
    enabled: Boolean,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    Box(
        modifier
            .height(32.dp)
            .background(
                if (selected) NspColors.Cyan.copy(alpha = 0.16f) else NspColors.Panel2,
                RoundedCornerShape(8.dp)
            )
            .clickable(enabled = enabled) { onClick() },
        contentAlignment = Alignment.Center
    ) {
        Text(
            label,
            fontSize = 11.sp,
            color = if (selected) NspColors.Cyan else NspColors.Dim,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal
        )
    }
}

@Composable
private fun ProgressRow(label: String, progress: Double, color: Color) {
    Column(Modifier.fillMaxWidth()) {
        Text(label, fontSize = 9.sp, color = NspColors.Dim)
        Spacer(Modifier.height(4.dp))
        Box(
            Modifier
                .fillMaxWidth()
                .height(6.dp)
                .background(NspColors.Track, RoundedCornerShape(3.dp))
        ) {
            Box(
                Modifier
                    .fillMaxWidth(progress.toFloat().coerceIn(0f, 1f))
                    .height(6.dp)
                    .background(color, RoundedCornerShape(3.dp))
            )
        }
    }
}

@Composable
private fun NumField(
    label: String,
    value: String,
    decimal: Boolean,
    enabled: Boolean,
    onChange: (String) -> Unit
) {
    OutlinedTextField(
        value = value,
        onValueChange = { v ->
            val filtered = v.filter { c -> c.isDigit() || (decimal && c == '.') }
            onChange(filtered)
        },
        label = { Text(label, fontSize = 10.sp) },
        singleLine = true,
        enabled = enabled,
        keyboardOptions = KeyboardOptions(
            keyboardType = if (decimal) KeyboardType.Decimal else KeyboardType.Number
        ),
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

private fun fmtGb(gb: Double): String =
    if (gb == gb.toInt().toDouble()) gb.toInt().toString() else String.format("%.1f", gb)

private fun fmtSec(sec: Int): String = when {
    sec % 60 == 0 -> "${sec / 60} 分"
    else -> "$sec s"
}
