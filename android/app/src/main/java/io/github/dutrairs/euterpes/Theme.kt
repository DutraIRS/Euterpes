package io.github.dutrairs.euterpes

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.sp

/**
 * Every colour of one theme, the same as the desktop's (euterpes/ui/theme.py): the window and its
 * surfaces, text, the accent, the paper and ink of the score, and the colours of LilyPond text.
 */
data class Palette(
    val name: String,
    val dark: Boolean,
    val window: Color,
    val surface: Color,
    val surfaceAlt: Color,
    val sidebar: Color,
    val hover: Color,
    val border: Color,
    val borderStrong: Color,
    val text: Color,
    val textSecondary: Color,
    val textMuted: Color,
    val accent: Color,
    val onAccent: Color,
    val accentSubtle: Color,
    val success: Color,
    val warning: Color,
    val danger: Color,
    val paper: Color,
    val ink: Color,
    val cursor: Color,
    val heart: Color,
    val syntax: Syntax,
)

/** The colours of the LilyPond text panel. */
data class Syntax(
    val comment: Color,
    val string: Color,
    val command: Color,
    val scheme: Color,
    val number: Color,
    val brace: Color,
)

private fun c(hex: Long) = Color(hex)

/** A colour written as the desktop writes a translucent one: #aarrggbb. */
private fun argb(hex: Long) = Color(hex.toInt())

private val LightSyntax = Syntax(
    comment = c(0xFF6E7781), string = c(0xFF1A7F37), command = c(0xFF5B3FA0),
    scheme = c(0xFF9A3A8C), number = c(0xFFB35900), brace = c(0xFF8A6D3B),
)
private val DarkSyntax = Syntax(
    comment = c(0xFF8B949E), string = c(0xFF7EE2A8), command = c(0xFFC4B1F2),
    scheme = c(0xFFF0A6D8), number = c(0xFFFFB86B), brace = c(0xFFD8B67A),
)

val Light = Palette(
    name = "light", dark = false,
    window = c(0xFFF3F3F3), surface = c(0xFFFFFFFF), surfaceAlt = c(0xFFFAFAFA),
    sidebar = c(0xFFEBEBEB), hover = argb(0x0F000000), border = c(0xFFE5E5E5),
    borderStrong = c(0xFFCFCFCF), text = c(0xFF1B1B1B), textSecondary = c(0xFF5D5D5D),
    textMuted = c(0xFF8A8A8A), accent = c(0xFF6B4FA0), onAccent = c(0xFFFFFFFF),
    accentSubtle = argb(0x246B4FA0), success = c(0xFF1A7F37), warning = c(0xFFB35900),
    danger = c(0xFFC42B1C), paper = c(0xFFFBFAF6), ink = c(0xFF1B1B1F), cursor = c(0xFFD04A4A),
    heart = c(0xFFE0457B), syntax = LightSyntax,
)

val Dark = Palette(
    name = "dark", dark = true,
    window = c(0xFF202020), surface = c(0xFF2B2B2B), surfaceAlt = c(0xFF272727),
    sidebar = c(0xFF1C1C1C), hover = argb(0x14FFFFFF), border = c(0xFF3A3A3A),
    borderStrong = c(0xFF4D4D4D), text = c(0xFFF3F3F3), textSecondary = c(0xFFC5C5C5),
    textMuted = c(0xFF9A9A9A), accent = c(0xFFB9A2E0), onAccent = c(0xFF1B1430),
    accentSubtle = argb(0x33B9A2E0), success = c(0xFF6CCB5F), warning = c(0xFFF0B35A),
    danger = c(0xFFFF99A4), paper = c(0xFF26262B), ink = c(0xFFE9E7E2), cursor = c(0xFFFF6B6B),
    heart = c(0xFFFF7AA8), syntax = DarkSyntax,
)

val Sepia = Light.copy(
    name = "sepia",
    window = c(0xFFECE3D0), surface = c(0xFFF7F0E1), surfaceAlt = c(0xFFF2E9D6),
    sidebar = c(0xFFE3D8C1), hover = argb(0x14563C1F), border = c(0xFFDCCFB4),
    borderStrong = c(0xFFC7B796), text = c(0xFF3B2F22), textSecondary = c(0xFF6B5A45),
    textMuted = c(0xFF93806A), accent = c(0xFF9C4F2E), accentSubtle = argb(0x249C4F2E),
    paper = c(0xFFF6EDD8), ink = c(0xFF33281C), cursor = c(0xFFB8452F), heart = c(0xFFB02D62),
    syntax = LightSyntax.copy(command = c(0xFF8A3F22), string = c(0xFF4F7A28), brace = c(0xFF7A5A2E)),
)

val Midnight = Dark.copy(
    name = "midnight",
    window = c(0xFF0F1724), surface = c(0xFF162133), surfaceAlt = c(0xFF131D2D),
    sidebar = c(0xFF0B121D), hover = argb(0x18A8C7FA), border = c(0xFF22314A),
    borderStrong = c(0xFF31446A), text = c(0xFFE3EAF5), textSecondary = c(0xFFAEBBD0),
    textMuted = c(0xFF7D8BA3), accent = c(0xFF7AA2F7), onAccent = c(0xFF0B1220),
    accentSubtle = argb(0x337AA2F7), paper = c(0xFF121C2B), ink = c(0xFFDDE6F3),
    cursor = c(0xFFFF7A90),
)

/** The dark theme on true black, for OLED screens: black pixels are switched off. */
val TrueBlack = Dark.copy(
    name = "black",
    window = c(0xFF000000), surface = c(0xFF000000), surfaceAlt = c(0xFF0A0A0A),
    sidebar = c(0xFF000000), hover = argb(0x1AFFFFFF), border = c(0xFF262626),
    borderStrong = c(0xFF3A3A3A), paper = c(0xFF000000),
)

val Contrast = Dark.copy(
    name = "contrast",
    window = c(0xFF000000), surface = c(0xFF000000), surfaceAlt = c(0xFF0A0A0A),
    sidebar = c(0xFF000000), hover = argb(0x33FFFFFF), border = c(0xFFFFFFFF),
    borderStrong = c(0xFFFFFFFF), text = c(0xFFFFFFFF), textSecondary = c(0xFFFFFFFF),
    textMuted = c(0xFFD0D0D0), accent = c(0xFFFFD400), onAccent = c(0xFF000000),
    accentSubtle = argb(0x55FFD400), success = c(0xFF3FF23F), warning = c(0xFFFFB000),
    danger = c(0xFFFF4D4D), paper = c(0xFF000000), ink = c(0xFFFFFFFF), cursor = c(0xFF00E5FF),
    heart = c(0xFFFF66A3),
    syntax = Syntax(
        comment = c(0xFFC0C0C0), string = c(0xFF3FF23F), command = c(0xFFFFD400),
        scheme = c(0xFFFF66FF), number = c(0xFF00E5FF), brace = c(0xFFFFFFFF),
    ),
)

/** The themes by setting value, in the order the options list them. */
val Themes = listOf("system", "light", "dark", "sepia", "midnight", "black", "contrast")

/** The palette of a setting value; "system" follows the system's light or dark. */
fun paletteOf(name: String, systemDark: Boolean): Palette = when (name) {
    "light" -> Light
    "dark" -> Dark
    "sepia" -> Sepia
    "midnight" -> Midnight
    "black" -> TrueBlack
    "contrast" -> Contrast
    else -> if (systemDark) Dark else Light
}

val LocalPalette = staticCompositionLocalOf { Light }

/** The palette in use. */
val colours: Palette
    @Composable get() = LocalPalette.current

/** Puts a theme on everything inside, as Material colours and as the desktop's own palette. */
@Composable
fun EuterpesTheme(themeName: String, accent: Int = 0, text: Int = 0, content: @Composable () -> Unit) {
    val palette = paletteOf(themeName, isSystemInDarkTheme()).customised(accent, text)
    val scheme = if (palette.dark) {
        darkColorScheme(
            primary = palette.accent, onPrimary = palette.onAccent,
            background = palette.window, surface = palette.surface,
            onBackground = palette.text, onSurface = palette.text,
            surfaceVariant = palette.surfaceAlt, outline = palette.borderStrong,
        )
    } else {
        lightColorScheme(
            primary = palette.accent, onPrimary = palette.onAccent,
            background = palette.window, surface = palette.surface,
            onBackground = palette.text, onSurface = palette.text,
            surfaceVariant = palette.surfaceAlt, outline = palette.borderStrong,
        )
    }
    val type = MaterialTheme.typography.copy(
        bodyMedium = TextStyle(fontSize = 14.sp, color = palette.text),
    )
    CompositionLocalProvider(LocalPalette provides palette) {
        MaterialTheme(colorScheme = scheme, typography = type, content = content)
    }
}
