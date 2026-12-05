package com.netspeedpro.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.Typography
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/** 与 Windows 版一致的深色科技配色 */
object NspColors {
    val Bg = Color(0xFF060A12)
    val Panel = Color(0xFF0C1424)
    val Panel2 = Color(0xFF101B2E)
    val Line = Color(0xFF1B2A44)
    val Cyan = Color(0xFF00E5FF)
    val Blue = Color(0xFF2D7BFF)
    val Text = Color(0xFFDCE7F5)
    val Dim = Color(0xFF7E90AC)
    val Warn = Color(0xFFFFB020)
    val Bad = Color(0xFFFF5A6E)
    val Good = Color(0xFF2BE39B)
}

private val scheme = darkColorScheme(
    primary = NspColors.Cyan,
    onPrimary = Color(0xFF04121C),
    secondary = NspColors.Blue,
    onSecondary = Color.White,
    background = NspColors.Bg,
    onBackground = NspColors.Text,
    surface = NspColors.Panel,
    onSurface = NspColors.Text,
    surfaceVariant = NspColors.Panel2,
    onSurfaceVariant = NspColors.Dim,
    outline = NspColors.Line,
    error = NspColors.Bad
)

private val nspTypography = Typography(
    displayLarge = TextStyle(fontSize = 54.sp, fontWeight = FontWeight.Bold),
    titleLarge = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.SemiBold),
    titleMedium = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Medium),
    bodyMedium = TextStyle(fontSize = 13.sp),
    bodySmall = TextStyle(fontSize = 11.sp),
    labelSmall = TextStyle(fontSize = 10.sp, letterSpacing = 0.5.sp)
)

@Composable
fun NspTheme(content: @Composable () -> Unit) {
    // 始终深色：产品设计即深色科技风（系统深色模式同样生效）
    isSystemInDarkTheme()
    MaterialTheme(colorScheme = scheme, typography = nspTypography, content = content)
}