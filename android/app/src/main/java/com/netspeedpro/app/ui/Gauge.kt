package com.netspeedpro.app.ui

import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.unit.dp
import com.netspeedpro.app.ui.theme.NspColors
import kotlin.math.cos
import kotlin.math.sin

/**
 * 大型圆形测速仪表盘：240° 弧形刻度 + 渐变进度 + 中央数值。
 * 与 Windows 版仪表盘同一视觉语言（蓝/青渐变、弧端光点、副指标）。
 */
@Composable
fun SpeedGauge(
    valueBps: Double,
    unit: String,
    label: String,
    subLabel: String,
    subValue: String,
    modifier: Modifier = Modifier,
    active: Boolean = false
) {
    val scale = niceScale(displayValue(valueBps, unit))
    val ratio = (displayValue(valueBps, unit) / scale).toFloat().coerceIn(0f, 1f)

    Box(modifier) {
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width
            val h = size.height
            val cx = w / 2f
            val cy = h / 2f
            val radius = minOf(w, h) / 2f * 0.86f
            val stroke = radius * 0.12f
            val startAngle = 150f
            val sweepTotal = 240f

            // 外圈刻度
            val tickPaint = Paint().apply {
                isAntiAlias = true
                color = NspColors.Tick.copy(alpha = 0.45f).toArgb()
                strokeWidth = 2f
                strokeCap = Paint.Cap.ROUND
            }
            for (i in 0..20) {
                val a = Math.toRadians((startAngle + sweepTotal * i / 20f).toDouble())
                val r1 = radius + stroke * 0.75f
                val r2 = radius + stroke * (if (i % 5 == 0) 1.05f else 0.92f)
                drawContext.canvas.nativeCanvas.drawLine(
                    cx + (cos(a) * r1).toFloat(), cy + (sin(a) * r1).toFloat(),
                    cx + (cos(a) * r2).toFloat(), cy + (sin(a) * r2).toFloat(),
                    tickPaint
                )
            }

            // 轨道
            drawArc(
                color = NspColors.Track,
                startAngle = startAngle,
                sweepAngle = sweepTotal,
                useCenter = false,
                topLeft = Offset(cx - radius, cy - radius),
                size = Size(radius * 2, radius * 2),
                style = Stroke(width = stroke, cap = StrokeCap.Round)
            )

            // 进度弧
            if (ratio > 0.002f) {
                drawArc(
                    brush = Brush.sweepGradient(
                        colors = listOf(
                            NspColors.Blue, NspColors.Cyan,
                            NspColors.AccentSoft, NspColors.Blue
                        ),
                        center = Offset(cx, cy)
                    ),
                    startAngle = startAngle,
                    sweepAngle = sweepTotal * ratio,
                    useCenter = false,
                    topLeft = Offset(cx - radius, cy - radius),
                    size = Size(radius * 2, radius * 2),
                    style = Stroke(width = stroke, cap = StrokeCap.Round)
                )
                // 弧端光点
                val a = Math.toRadians((startAngle + sweepTotal * ratio).toDouble())
                val px = cx + (cos(a) * radius).toFloat()
                val py = cy + (sin(a) * radius).toFloat()
                drawCircle(NspColors.Cyan, radius = stroke * 0.42f, center = Offset(px, py))
                drawCircle(NspColors.Cyan.copy(alpha = 0.33f), radius = stroke * 0.9f, center = Offset(px, py))
            }

            // 最小/最大刻度文字
            val labelPaint = Paint().apply {
                isAntiAlias = true
                color = NspColors.Tick.copy(alpha = 0.75f).toArgb()
                textSize = radius * 0.115f
                textAlign = Paint.Align.CENTER
                typeface = Typeface.create(Typeface.DEFAULT, Typeface.NORMAL)
            }
            val a0 = Math.toRadians(startAngle.toDouble())
            drawContext.canvas.nativeCanvas.drawText(
                "0", cx + (cos(a0) * (radius - stroke * 2.15f)).toFloat(),
                cy + (sin(a0) * (radius - stroke * 2.15f)).toFloat() + labelPaint.textSize / 3,
                labelPaint
            )
            val a1 = Math.toRadians((startAngle + sweepTotal).toDouble())
            drawContext.canvas.nativeCanvas.drawText(
                fmtTick(scale), cx + (cos(a1) * (radius - stroke * 2.15f)).toFloat(),
                cy + (sin(a1) * (radius - stroke * 2.15f)).toFloat() + labelPaint.textSize / 3,
                labelPaint
            )

            // 中央文字：先量宽度再定字号，避免长数值压到弧线、也避免撞上上下标签
            val valueTypeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
            val shown = if (active) valueBps else 0.0
            val txt = if (shown < 1.0) "0.00" else trimNumber(displayValue(shown, unit))

            val measure = Paint().apply { typeface = valueTypeface; textSize = 100f }
            val widthPerSize = (measure.measureText(txt) / 100f).coerceAtLeast(0.01f)
            val innerWidth = radius * 1.46f
            // 基准字号随半径走，位数多（如 1234.5）时按可用宽度收缩，最多缩到 0.34R
            var valueSize = radius * 0.58f
            valueSize = minOf(valueSize, innerWidth / widthPerSize)
            valueSize = valueSize.coerceAtLeast(radius * 0.34f)

            val valuePaint = Paint(measure).apply {
                isAntiAlias = true
                color = NspColors.Cyan.toArgb()
                textSize = valueSize
                textAlign = Paint.Align.CENTER
            }
            val fm = valuePaint.fontMetrics
            val capTopRatio = -fm.ascent / valueSize          // 数字顶部相对基线的比例
            val descentRatio = fm.descent / valueSize
            val valueBaseline = cy + valueSize * 0.22f
            // 顶部越界时整体下移，保证数字顶端永远在标签基线下方留出空隙
            val labelSize = radius * 0.125f
            val labelBaseline = cy - radius * 0.44f
            val minGap = radius * 0.10f
            val digitTop = valueBaseline - valueSize * capTopRatio
            val shiftDown = if (digitTop < labelBaseline + minGap) labelBaseline + minGap - digitTop else 0f
            val valueY = valueBaseline + shiftDown
            drawContext.canvas.nativeCanvas.drawText(txt, cx, valueY, valuePaint)

            // 单位
            val unitSize = radius * 0.145f
            val unitPaint = Paint().apply {
                isAntiAlias = true
                color = NspColors.Tick.copy(alpha = 0.9f).toArgb()
                textSize = unitSize
                textAlign = Paint.Align.CENTER
            }
            val labelPaint2 = Paint().apply {
                isAntiAlias = true
                color = NspColors.Tick.copy(alpha = 0.9f).toArgb()
                textSize = labelSize
                textAlign = Paint.Align.CENTER
            }
            drawContext.canvas.nativeCanvas.drawText(label, cx, labelBaseline, labelPaint2)
            val unitY = valueY + valueSize * descentRatio + unitSize * 0.78f + radius * 0.06f
            drawContext.canvas.nativeCanvas.drawText(unit, cx, unitY, unitPaint)

            // 副指标：紧接单位下方，且不越过仪表盘下沿
            val subSize = radius * 0.13f
            val subPaint = Paint().apply {
                isAntiAlias = true
                color = NspColors.Text.copy(alpha = 0.8f).toArgb()
                textSize = subSize
                textAlign = Paint.Align.CENTER
            }
            val subY = (unitY + subSize * 1.55f).coerceAtMost(cy + radius * 0.78f)
            drawContext.canvas.nativeCanvas.drawText("$subLabel $subValue", cx, subY, subPaint)
        }
    }
}

private fun displayValue(bps: Double, unit: String): Double = when (unit) {
    "Mbps" -> bps * 8.0 / 1_000_000.0
    "MB/s" -> bps / 1_048_576.0
    else -> bps / 1024.0
}

private fun niceScale(v: Double): Double {
    val base = when {
        v <= 10 -> 10.0
        v <= 25 -> 25.0
        v <= 50 -> 50.0
        v <= 100 -> 100.0
        v <= 250 -> 250.0
        v <= 500 -> 500.0
        v <= 1000 -> 1000.0
        else -> 2000.0
    }
    var s = base
    while (s < v) s *= 2
    return s
}

private fun fmtTick(v: Double): String =
    if (v >= 1000) String.format("%.0f", v) else if (v >= 10) String.format("%.0f", v)
    else String.format("%.0f", v)

private fun trimNumber(v: Double): String = when {
    v >= 1000 -> String.format("%.0f", v)
    v >= 100 -> String.format("%.1f", v)
    else -> String.format("%.2f", v)
}