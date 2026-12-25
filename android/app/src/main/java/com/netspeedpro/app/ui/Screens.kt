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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Divider
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.Canvas
import com.netspeedpro.app.core.SpeedUiState
import com.netspeedpro.app.core.TestResult
import com.netspeedpro.app.core.ThreadStat
import com.netspeedpro.app.core.Units
import com.netspeedpro.app.ui.theme.NspColors

@Composable
fun PanelCard(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Card(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(containerColor = NspColors.Panel),
        border = androidx.compose.foundation.BorderStroke(1.dp, NspColors.Line)
    ) { Box(Modifier.padding(14.dp)) { content() } }
}

@Composable
fun Metric(label: String, value: String, unit: String, color: Color = NspColors.Text, modifier: Modifier = Modifier) {
    Column(modifier = modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(label, fontSize = 11.sp, color = NspColors.Dim)
        Row(verticalAlignment = Alignment.Bottom) {
            Text(value, fontSize = 18.sp, fontWeight = FontWeight.SemiBold, color = color)
            if (unit.isNotEmpty()) {
                Text(" $unit", fontSize = 10.sp, color = NspColors.Dim)
            }
        }
    }
}

/** 下载/上传共用的迷你速度曲线 */
@Composable
fun Sparkline(samples: List<Float>, color: Color, modifier: Modifier = Modifier) {
    Canvas(modifier) {
        if (samples.size < 2) return@Canvas
        val maxV = (samples.maxOrNull() ?: 1f).coerceAtLeast(1f)
        val w = size.width
        val h = size.height
        val step = w / (samples.size - 1)
        val path = Path()
        samples.forEachIndexed { i, v ->
            val x = i * step
            val y = h - (v / maxV) * h
            if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
        }
        drawPath(path, color = color, style = Stroke(width = 2.2f))
        val fill = Path().apply {
            addPath(path)
            lineTo(w, h)
            lineTo(0f, h)
            close()
        }
        drawPath(fill, color = color.copy(alpha = 0.12f))
    }
}

@Composable
fun ThreadChips(current: Int, enabled: Boolean, onPick: (Int) -> Unit) {
    Row(
        Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        listOf(1, 2, 4, 8, 16, 32, 64).forEach { n ->
            val sel = current == n
            Box(
                Modifier
                    .weight(1f)
                    .height(30.dp)
                    .background(
                        if (sel) NspColors.Cyan.copy(alpha = 0.16f) else NspColors.Panel2,
                        RoundedCornerShape(8.dp)
                    )
                    .clickable(enabled = enabled) { onPick(n) },
                contentAlignment = Alignment.Center
            ) {
                Text(
                    "$n",
                    fontSize = 12.sp,
                    color = if (sel) NspColors.Cyan else NspColors.Dim,
                    fontWeight = if (sel) FontWeight.Bold else FontWeight.Normal
                )
            }
        }
    }
}

@Composable
fun DashboardScreen(
    st: SpeedUiState,
    onStart: () -> Unit,
    onPause: () -> Unit,
    onResume: () -> Unit,
    onStop: () -> Unit,
    onThreads: (Int) -> Unit,
    onUnit: (String) -> Unit
) {
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp)
    ) {
        Spacer(Modifier.height(8.dp))
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("NET SPEED PRO", fontSize = 17.sp, fontWeight = FontWeight.Bold, color = NspColors.Text)
                Text(
                    "真实多线程网络测速 · Android",
                    fontSize = 10.sp, color = NspColors.Dim
                )
            }
            val netColor = when {
                st.netType.contains("Wi", true) -> NspColors.Good
                st.netType.contains("5G", true) || st.netType.contains("4G", true) -> NspColors.Cyan
                else -> NspColors.Warn
            }
            Box(
                Modifier
                    .background(netColor.copy(alpha = 0.14f), RoundedCornerShape(20.dp))
                    .padding(horizontal = 10.dp, vertical = 5.dp)
            ) {
                Text(st.netType.ifBlank { "网络检测中" }, fontSize = 10.sp, color = netColor)
            }
        }

        Spacer(Modifier.height(10.dp))

        // 单位切换
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf(Units.MBPS, Units.MBs, Units.KBs).forEach { u ->
                val sel = st.unit == u
                Box(
                    Modifier
                        .background(
                            if (sel) NspColors.Blue.copy(alpha = 0.22f) else NspColors.Panel2,
                            RoundedCornerShape(6.dp)
                        )
                        .padding(horizontal = 12.dp, vertical = 5.dp)
                        .clickable { onUnit(u) }
                ) {
                    Text(u, fontSize = 11.sp, color = if (sel) NspColors.Cyan else NspColors.Dim)
                }
            }
        }

        Spacer(Modifier.height(6.dp))

        val showingUp = st.phase == "上传测速"
        val live = if (showingUp) st.upBps else st.downBps
        SpeedGauge(
            valueBps = if (st.running) live else (st.result?.let { if (showingUp) it.ulAvg else it.dlAvg } ?: 0.0),
            unit = st.unit,
            label = if (showingUp) "UPLOAD" else "DOWNLOAD",
            subLabel = if (st.running) st.phase else (st.phase),
            subValue = if (st.running) "${(st.progress * 100).toInt()}%" else "",
            modifier = Modifier
                .fillMaxWidth()
                .height(238.dp),
            active = st.running || st.result != null
        )

        // 三个关键指标
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            Metric("PING", if (st.ping > 0) String.format("%.0f", st.ping) else "--", "ms", NspColors.Cyan)
            Metric("JITTER", if (st.jitter > 0) String.format("%.1f", st.jitter) else "--", "ms", NspColors.Text)
            Metric("丢包", String.format("%.1f", st.loss), "%", if (st.loss > 1) NspColors.Bad else NspColors.Good)
        }

        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            PanelCard(Modifier.weight(1f)) {
                Column {
                    Text("下载 DOWNLOAD", fontSize = 10.sp, color = NspColors.Dim)
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(
                            Units.fmtSpeed(if (st.running) st.avgDown else (st.result?.dlAvg ?: 0.0), st.unit),
                            fontSize = 20.sp, fontWeight = FontWeight.Bold, color = NspColors.Cyan
                        )
                        Text(" ${st.unit}", fontSize = 10.sp, color = NspColors.Dim)
                    }
                    Sparkline(
                        st.downSamples, NspColors.Cyan,
                        Modifier
                            .fillMaxWidth()
                            .height(34.dp)
                    )
                    Text(
                        "峰值 ${Units.fmtSpeed(st.maxDown, st.unit)} · ${Units.fmtBytes(st.bytes)}",
                        fontSize = 9.sp, color = NspColors.Dim
                    )
                }
            }
            PanelCard(Modifier.weight(1f)) {
                Column {
                    Text("上传 UPLOAD", fontSize = 10.sp, color = NspColors.Dim)
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(
                            Units.fmtSpeed(if (st.running) st.avgUp else (st.result?.ulAvg ?: 0.0), st.unit),
                            fontSize = 20.sp, fontWeight = FontWeight.Bold, color = NspColors.Blue
                        )
                        Text(" ${st.unit}", fontSize = 10.sp, color = NspColors.Dim)
                    }
                    Sparkline(
                        st.upSamples, NspColors.Blue,
                        Modifier
                            .fillMaxWidth()
                            .height(34.dp)
                    )
                    Text(
                        "峰值 ${Units.fmtSpeed(st.maxUp, st.unit)} · " +
                            (if (st.running) "活跃 ${st.activeThreads} 线程" else "${st.threads} 线程"),
                        fontSize = 9.sp, color = NspColors.Dim
                    )
                }
            }
        }

        Spacer(Modifier.height(10.dp))
        Text("线程数 THREADS", fontSize = 10.sp, color = NspColors.Dim)
        Spacer(Modifier.height(5.dp))
        ThreadChips(st.threads, !st.running) { onThreads(it) }

        Spacer(Modifier.height(14.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button(
                onClick = {
                    when {
                        !st.running -> onStart()
                        st.paused -> onResume()
                        else -> onPause()
                    }
                },
                modifier = Modifier
                    .weight(1f)
                    .height(50.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (st.running && !st.paused) NspColors.Warn else NspColors.Cyan,
                    contentColor = NspColors.OnAccent
                ),
                shape = RoundedCornerShape(12.dp)
            ) {
                Text(
                    when {
                        !st.running -> "开始测速"
                        st.paused -> "继续"
                        else -> "暂停"
                    },
                    fontSize = 15.sp, fontWeight = FontWeight.Bold
                )
            }
            OutlinedButton(
                onClick = onStop,
                enabled = st.running,
                modifier = Modifier
                    .width(96.dp)
                    .height(50.dp),
                shape = RoundedCornerShape(12.dp)
            ) { Text("停止", fontSize = 14.sp) }
        }

        Spacer(Modifier.height(10.dp))
        Text(
            st.message.ifBlank { "点击开始测速，将进行真实的多线程下载/上传测试" },
            fontSize = 10.sp, color = NspColors.Dim,
            modifier = Modifier.fillMaxWidth(),
            textAlign = TextAlign.Center
        )

        st.result?.let { r ->
            Spacer(Modifier.height(12.dp))
            ResultCard(r, st.unit)
        }
        Spacer(Modifier.height(18.dp))
    }
}

@Composable
fun ResultCard(r: TestResult, unit: String) {
    val isStress = r.kind == TestResult.KIND_STRESS
    val upOnly = isStress && r.bytesUl > 0 && r.bytesDl == 0L
    PanelCard(Modifier.fillMaxWidth()) {
        Column {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(
                    when {
                        r.cancelled && isStress -> "本次压测已中止"
                        r.cancelled -> "本次测速已中止"
                        isStress -> "压测结果 · " + (if (upOnly) "上传压力" else "下载压力")
                        else -> "测速结果"
                    },
                    fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = NspColors.Text
                )
                Spacer(Modifier.weight(1f))
                Text(r.time, fontSize = 9.sp, color = NspColors.Dim)
            }
            Spacer(Modifier.height(8.dp))
            if (isStress && upOnly) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Metric("上传均值", Units.fmtSpeed(r.ulAvg, unit), unit, NspColors.Blue)
                    Metric("上传峰值", Units.fmtSpeed(r.ulMax, unit), unit, NspColors.Blue)
                    Metric("传输量", Units.fmtBytes(r.bytesUl), "", NspColors.Text)
                }
            } else if (isStress) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Metric("下载均值", Units.fmtSpeed(r.dlAvg, unit), unit, NspColors.Cyan)
                    Metric("下载峰值", Units.fmtSpeed(r.dlMax, unit), unit, NspColors.Cyan)
                    Metric("传输量", Units.fmtBytes(r.bytesDl), "", NspColors.Text)
                }
            } else {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Metric("下载均值", Units.fmtSpeed(r.dlAvg, unit), unit, NspColors.Cyan)
                    Metric("下载峰值", Units.fmtSpeed(r.dlMax, unit), unit, NspColors.Cyan)
                    Metric("上传均值", Units.fmtSpeed(r.ulAvg, unit), unit, NspColors.Blue)
                    Metric("上传峰值", Units.fmtSpeed(r.ulMax, unit), unit, NspColors.Blue)
                }
            }
            Spacer(Modifier.height(8.dp))
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Metric("Ping", String.format("%.0f", r.ping), "ms")
                Metric("Jitter", String.format("%.1f", r.jitter), "ms")
                Metric("丢包", String.format("%.1f", r.loss), "%")
                Metric("线程", r.threads.toString(), "")
                Metric("耗时", String.format("%.1f", r.duration), "s")
            }
            Spacer(Modifier.height(8.dp))
            Text(
                "下载量 ${Units.fmtBytes(r.bytesDl)} · 上传量 ${Units.fmtBytes(r.bytesUl)} · ${r.netType}",
                fontSize = 9.sp, color = NspColors.Dim
            )
            Text(
                "服务器 ${r.server}",
                fontSize = 9.sp, color = NspColors.Dim, maxLines = 1
            )
        }
    }
}

@Composable
fun ThreadsScreen(st: SpeedUiState) {
    Column(
        Modifier
            .fillMaxSize()
            .padding(horizontal = 16.dp)
    ) {
        Spacer(Modifier.height(10.dp))
        Text("线程管理中心", fontSize = 16.sp, fontWeight = FontWeight.Bold, color = NspColors.Text)
        Text("实时监控每个连接的传输速率与分配区段", fontSize = 10.sp, color = NspColors.Dim)
        Spacer(Modifier.height(10.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PanelCard(Modifier.weight(1f)) { Metric("目标线程", st.threads.toString(), "", NspColors.Cyan) }
            PanelCard(Modifier.weight(1f)) { Metric("活跃线程", st.activeThreads.toString(), "", NspColors.Good) }
            PanelCard(Modifier.weight(1f)) { Metric("进度", "${(st.progress * 100).toInt()}", "%") }
        }
        Spacer(Modifier.height(10.dp))
        Text(
            if (st.running) "阶段：${st.phase}   已传输 ${Units.fmtBytes(st.bytes)}" else "当前无进行中的测速任务",
            fontSize = 10.sp, color = NspColors.Dim
        )
        Spacer(Modifier.height(8.dp))

        val rows: List<ThreadStat> = st.threadStats
        if (rows.isEmpty()) {
            Box(
                Modifier
                    .fillMaxWidth()
                    .height(220.dp)
                    .background(NspColors.Panel, RoundedCornerShape(14.dp)),
                contentAlignment = Alignment.Center
            ) { Text("开始测速后显示各线程实时速率", fontSize = 11.sp, color = NspColors.Dim) }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                items(rows) { t ->
                    val maxBps = (rows.maxOfOrNull { it.bps } ?: 1.0).coerceAtLeast(1.0)
                    Row(
                        Modifier
                            .fillMaxWidth()
                            .background(NspColors.Panel, RoundedCornerShape(10.dp))
                            .padding(horizontal = 12.dp, vertical = 9.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            "#${t.index.toString().padStart(2, '0')}",
                            fontSize = 11.sp, color = NspColors.Dim, modifier = Modifier.width(38.dp)
                        )
                        Box(
                            Modifier
                                .weight(1f)
                                .height(6.dp)
                                .background(NspColors.Panel2, RoundedCornerShape(3.dp))
                        ) {
                            val frac = (t.bps / maxBps).toFloat().coerceIn(0f, 1f)
                            Box(
                                Modifier
                                    .fillMaxWidth(frac)
                                    .height(6.dp)
                                    .background(
                                        if (t.state == 2) NspColors.Warn else NspColors.Cyan,
                                        RoundedCornerShape(3.dp)
                                    )
                            )
                        }
                        Spacer(Modifier.width(10.dp))
                        Text(
                            Units.fmtSpeed(t.bps, st.unit),
                            fontSize = 11.sp, color = NspColors.Text, modifier = Modifier.width(60.dp),
                            textAlign = TextAlign.End
                        )
                        Text(
                            Units.fmtBytes(t.bytes),
                            fontSize = 9.sp, color = NspColors.Dim, modifier = Modifier.width(62.dp),
                            textAlign = TextAlign.End
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun HistoryScreen(rows: List<TestResult>, unit: String, onClear: () -> Unit, onExport: () -> Unit) {
    Column(
        Modifier
            .fillMaxSize()
            .padding(horizontal = 16.dp)
    ) {
        Spacer(Modifier.height(10.dp))
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("测速历史", fontSize = 16.sp, fontWeight = FontWeight.Bold, color = NspColors.Text)
                Text("共 ${rows.size} 条记录，本地 SQLite 存储", fontSize = 10.sp, color = NspColors.Dim)
            }
            OutlinedButton(onClick = onExport, shape = RoundedCornerShape(8.dp)) {
                Text("导出/分享", fontSize = 11.sp)
            }
            Spacer(Modifier.width(6.dp))
            OutlinedButton(onClick = onClear, shape = RoundedCornerShape(8.dp)) {
                Text("清空", fontSize = 11.sp, color = NspColors.Bad)
            }
        }
        Spacer(Modifier.height(10.dp))

        if (rows.isEmpty()) {
            Box(
                Modifier
                    .fillMaxWidth()
                    .height(220.dp)
                    .background(NspColors.Panel, RoundedCornerShape(14.dp)),
                contentAlignment = Alignment.Center
            ) { Text("暂无历史记录", fontSize = 11.sp, color = NspColors.Dim) }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(rows) { r ->
                    val isStress = r.kind == TestResult.KIND_STRESS
                    PanelCard(Modifier.fillMaxWidth()) {
                        Column {
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                Text(r.time, fontSize = 11.sp, color = NspColors.Text)
                                if (isStress) {
                                    Spacer(Modifier.width(6.dp))
                                    Box(
                                        Modifier
                                            .background(
                                                NspColors.Warn.copy(alpha = 0.16f),
                                                RoundedCornerShape(6.dp)
                                            )
                                            .padding(horizontal = 6.dp, vertical = 2.dp)
                                    ) {
                                        Text("压测", fontSize = 8.sp, color = NspColors.Warn)
                                    }
                                }
                                Spacer(Modifier.weight(1f))
                                Text(
                                    "${r.threads} 线程 · ${String.format("%.1f", r.duration)}s",
                                    fontSize = 9.sp, color = NspColors.Dim
                                )
                            }
                            Spacer(Modifier.height(6.dp))
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Metric("下载", Units.fmtSpeed(r.dlAvg, unit), unit, NspColors.Cyan)
                                Metric("上传", Units.fmtSpeed(r.ulAvg, unit), unit, NspColors.Blue)
                                Metric("Ping", String.format("%.0f", r.ping), "ms")
                                Metric("Jitter", String.format("%.1f", r.jitter), "ms")
                                Metric("丢包", String.format("%.1f", r.loss), "%")
                            }
                            Spacer(Modifier.height(4.dp))
                            Text(
                                r.netType + " · 下载 " + Units.fmtBytes(r.bytesDl) +
                                    if (isStress) " · 上传 " + Units.fmtBytes(r.bytesUl)
                                    else "",
                                fontSize = 9.sp, color = NspColors.Dim
                            )
                        }
                    }
                }
            }
        }
    }
}