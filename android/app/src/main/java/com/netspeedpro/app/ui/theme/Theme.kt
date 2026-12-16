package com.netspeedpro.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/** 主题模式取值（与 Windows 版 config.json 的 theme 字段保持一致） */
object NspThemeMode {
    const val SYSTEM = "system"
    const val LIGHT = "light"
    const val DARK = "dark"
}

/** 一套完整调色板：深色 / 浅色各一份，字段名与 Windows 版 theme.py 对应 */
data class NspPalette(
    val dark: Boolean,
    val bg: Color,
    val panel: Color,
    val panel2: Color,
    val line: Color,
    val cyan: Color,
    val blue: Color,
    val text: Color,
    val dim: Color,
    val warn: Color,
    val bad: Color,
    val good: Color,
    val onAccent: Color,
    val track: Color,
    val tick: Color,
    val accentSoft: Color
)

/** 深色科技风（原始配色，未改动） */
val DarkPalette = NspPalette(
    dark = true,
    bg = Color(0xFF060A12),
    panel = Color(0xFF0C1424),
    panel2 = Color(0xFF101B2E),
    line = Color(0xFF1B2A44),
    cyan = Color(0xFF00E5FF),
    blue = Color(0xFF2D7BFF),
    text = Color(0xFFDCE7F5),
    dim = Color(0xFF7E90AC),
    warn = Color(0xFFFFB020),
    bad = Color(0xFFFF5A6E),
    good = Color(0xFF2BE39B),
    onAccent = Color(0xFF04121C),
    track = Color(0xFF16233A),
    tick = Color(0xFF7E90AC),
    accentSoft = Color(0xFF6FF7FF)
)

/** 浅色模式：白底 + 深一档的青蓝，保证白底上的对比度 */
val LightPalette = NspPalette(
    dark = false,
    bg = Color(0xFFF2F6FC),
    panel = Color(0xFFFFFFFF),
    panel2 = Color(0xFFF7FAFE),
    line = Color(0xFFDCE5F1),
    cyan = Color(0xFF0091B8),
    blue = Color(0xFF1B6EF3),
    text = Color(0xFF0F1F2E),
    dim = Color(0xFF5C7085),
    warn = Color(0xFFB96A00),
    bad = Color(0xFFD32B4A),
    good = Color(0xFF00996A),
    onAccent = Color(0xFFFFFFFF),
    track = Color(0xFFE4EBF5),
    tick = Color(0xFF8496A9),
    accentSoft = Color(0xFF57D6EF)
)

/**
 * 全局调色板入口：属性名与旧版保持完全一致（Bg/Panel/.../Good），
 * 因此 Screens.kt、SettingsScreen.kt、Gauge.kt 里的引用无需改动。
 * 内部用 mutableStateOf 持有当前调色板 —— 组合期读取会订阅，切换主题自动重组；
 * Canvas 的 draw 块在绘制期读取，也能被快照系统观察到并重绘。
 */
object NspColors {
    private var palette by mutableStateOf(DarkPalette)

    /** 由 NspTheme 在组合开始时调用，把当前主题写入全局调色板 */
    internal fun bind(p: NspPalette) {
        if (palette !== p) palette = p
    }

    val isDark: Boolean get() = palette.dark

    val Bg: Color get() = palette.bg
    val Panel: Color get() = palette.panel
    val Panel2: Color get() = palette.panel2
    val Line: Color get() = palette.line
    val Cyan: Color get() = palette.cyan
    val Blue: Color get() = palette.blue
    val Text: Color get() = palette.text
    val Dim: Color get() = palette.dim
    val Warn: Color get() = palette.warn
    val Bad: Color get() = palette.bad
    val Good: Color get() = palette.good

    /** 强调色按钮上的文字/图标色 */
    val OnAccent: Color get() = palette.onAccent

    /** 仪表盘轨道底色 */
    val Track: Color get() = palette.track

    /** 仪表盘外圈刻度、单位说明文字底色 */
    val Tick: Color get() = palette.tick

    /** 进度弧渐变的高光端点 */
    val AccentSoft: Color get() = palette.accentSoft
}

private fun schemeOf(p: NspPalette) = if (p.dark) darkColorScheme(
    primary = p.cyan,
    onPrimary = p.onAccent,
    secondary = p.blue,
    onSecondary = Color.White,
    background = p.bg,
    onBackground = p.text,
    surface = p.panel,
    onSurface = p.text,
    surfaceVariant = p.panel2,
    onSurfaceVariant = p.dim,
    outline = p.line,
    error = p.bad
) else lightColorScheme(
    primary = p.cyan,
    onPrimary = p.onAccent,
    secondary = p.blue,
    onSecondary = Color.White,
    background = p.bg,
    onBackground = p.text,
    surface = p.panel,
    onSurface = p.text,
    surfaceVariant = p.panel2,
    onSurfaceVariant = p.dim,
    outline = p.line,
    error = p.bad
)

private val nspTypography = Typography(
    displayLarge = TextStyle(fontSize = 54.sp, fontWeight = FontWeight.Bold),
    titleLarge = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.SemiBold),
    titleMedium = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Medium),
    bodyMedium = TextStyle(fontSize = 13.sp),
    bodySmall = TextStyle(fontSize = 11.sp),
    labelSmall = TextStyle(fontSize = 10.sp, letterSpacing = 0.5.sp)
)

/**
 * 主题入口。
 *
 * @param themeMode system（跟随系统）/ light（浅色）/ dark（深色）
 */
@Composable
fun NspTheme(
    themeMode: String = NspThemeMode.SYSTEM,
    content: @Composable () -> Unit
) {
    val dark = when (themeMode) {
        NspThemeMode.LIGHT -> false
        NspThemeMode.DARK -> true
        else -> isSystemInDarkTheme()
    }
    val palette = if (dark) DarkPalette else LightPalette
    NspColors.bind(palette)
    MaterialTheme(colorScheme = schemeOf(palette), typography = nspTypography, content = content)
}