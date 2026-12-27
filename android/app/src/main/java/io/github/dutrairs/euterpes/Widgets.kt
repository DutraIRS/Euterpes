package io.github.dutrairs.euterpes

import androidx.annotation.DrawableRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.CompositingStrategy
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import android.graphics.Typeface
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The drawable of an icon, by the name the desktop gives it (euterpes/ui/icons.py). */
@DrawableRes
fun iconOf(name: String): Int = when (name) {
    "new" -> R.drawable.ic_new
    "open" -> R.drawable.ic_open
    "save" -> R.drawable.ic_save
    "import" -> R.drawable.ic_import
    "scan" -> R.drawable.ic_scan
    "record" -> R.drawable.ic_record
    "export" -> R.drawable.ic_export
    "undo" -> R.drawable.ic_undo
    "redo" -> R.drawable.ic_redo
    "zoom_in" -> R.drawable.ic_zoom_in
    "zoom_out" -> R.drawable.ic_zoom_out
    "play" -> R.drawable.ic_play
    "pause" -> R.drawable.ic_pause
    "stop" -> R.drawable.ic_stop
    "settings" -> R.drawable.ic_settings
    "heart" -> R.drawable.ic_heart
    "write" -> R.drawable.ic_write
    "latex" -> R.drawable.ic_latex
    "mic" -> R.drawable.ic_mic
    "mic_off" -> R.drawable.ic_mic_off
    "speaker" -> R.drawable.ic_speaker
    "speaker_off" -> R.drawable.ic_speaker_off
    "loop" -> R.drawable.ic_loop
    "warning" -> R.drawable.ic_warning
    "panel" -> R.drawable.ic_panel
    "library" -> R.drawable.ic_library
    "back" -> R.drawable.ic_back
    "forward" -> R.drawable.ic_forward
    "cut" -> R.drawable.ic_cut
    "copy" -> R.drawable.ic_copy
    "paste" -> R.drawable.ic_paste
    "metronome" -> R.drawable.ic_metronome
    "fork" -> R.drawable.ic_fork
    "piano" -> R.drawable.ic_piano
    "composition" -> R.drawable.ic_composition
    "tools" -> R.drawable.ic_tools
    "clear" -> R.drawable.ic_clear
    "pages" -> R.drawable.ic_pages
    "two_pages" -> R.drawable.ic_two_pages
    "landscape" -> R.drawable.ic_landscape
    "scroll" -> R.drawable.ic_scroll
    "follow" -> R.drawable.ic_follow
    "transpose" -> R.drawable.ic_transpose
    "hand" -> R.drawable.ic_hand
    "bar_one" -> R.drawable.ic_bar_one
    "bar_all" -> R.drawable.ic_bar_all
    "lyrics" -> R.drawable.ic_lyrics
    "more" -> R.drawable.ic_more
    "menu" -> R.drawable.ic_menu
    "step_up" -> R.drawable.ic_step_up
    "step_down" -> R.drawable.ic_step_down
    "octave_up" -> R.drawable.ic_octave_up
    "octave_down" -> R.drawable.ic_octave_down
    "select_all" -> R.drawable.ic_select_all
    else -> R.drawable.ic_help
}

private val Narrow = FontFamily(Typeface.create("sans-serif-condensed", Typeface.BOLD))

/** An icon in a colour: the theme's text colour unless another is given. */
@Composable
fun ToolIcon(name: String, size: Dp = 20.dp, tint: Color = colours.text) {
    if (name == "chord") {
        val font = with(LocalDensity.current) { (size * 0.65f).toSp() }
        // As wide as the words need, which is a little more than an icon.
        Box(Modifier.height(size).defaultMinSize(minWidth = size), contentAlignment = Alignment.Center) {
            Text("Am7", color = tint, fontSize = font, fontWeight = FontWeight.Bold, fontFamily = Narrow, maxLines = 1, softWrap = false)
        }
        return
    }
    // The Bar tools' drawings are wider than tall, as on the desktop (36 by 26).
    val wide = if (name.startsWith("bar_")) size * (36f / 26f) else size
    Icon(painterResource(iconOf(name)), contentDescription = null, Modifier.size(wide, size), tint = tint)
}

/** A flat tool button, as the desktop's QToolButton: an icon, a label beside or none. */
@Composable
fun ToolButton(
    icon: String,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    label: String = "",
    enabled: Boolean = true,
    checked: Boolean = false,
    tint: Color? = null,
    size: Dp = 20.dp,
    drawn: (@Composable (Color) -> Unit)? = null,
    shape: Shape = RoundedCornerShape(4.dp),
) {
    val palette = colours
    Row(
        modifier
            .clip(shape)
            .background(if (checked) palette.accentSubtle else Color.Transparent)
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = description }
            .defaultMinSize(minWidth = 40.dp, minHeight = 40.dp)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        val colour = if (enabled) tint ?: palette.text else palette.textMuted
        if (drawn != null) drawn(colour) else ToolIcon(icon, size, colour)
        if (label.isNotEmpty()) {
            Text(
                label,
                Modifier.padding(start = 6.dp),
                color = if (enabled) palette.text else palette.textMuted,
                fontSize = 14.sp,
            )
        }
    }
}

/** How wide the edge is over which a row that goes on past it fades out. */
private val FADE = 28.dp

/** A row that scrolls sideways, and fades out at an edge past which there is more of it. */
@Composable
fun Modifier.scrollsSideways(scroll: ScrollState = rememberScrollState()): Modifier {
    val fromRight = LocalLayoutDirection.current == LayoutDirection.Rtl
    return graphicsLayer { compositingStrategy = CompositingStrategy.Offscreen }
        .drawWithContent {
            drawContent()
            val fade = Size(FADE.toPx(), size.height)
            val left = if (fromRight) scroll.canScrollForward else scroll.canScrollBackward
            val right = if (fromRight) scroll.canScrollBackward else scroll.canScrollForward
            if (left) {
                val shade = Brush.horizontalGradient(listOf(Color.Transparent, Color.Black), 0f, fade.width)
                drawRect(shade, size = fade, blendMode = BlendMode.DstIn)
            }
            if (right) {
                val from = size.width - fade.width
                val shade = Brush.horizontalGradient(listOf(Color.Black, Color.Transparent), from, size.width)
                drawRect(shade, Offset(from, 0f), fade, blendMode = BlendMode.DstIn)
            }
        }
        .horizontalScroll(scroll)
}

/**
 * The buttons of a page: on as many lines as they need, so that every one is seen. Beside the
 * score of a phone on its side, where the height is short, they are one line that scrolls.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ButtonRow(buttons: @Composable () -> Unit) {
    val around = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
    val apart = Arrangement.spacedBy(8.dp)
    if (LocalLow.current) {
        Row(Modifier.fillMaxWidth().scrollsSideways().then(around), horizontalArrangement = apart) { buttons() }
    } else {
        FlowRow(Modifier.fillMaxWidth().then(around), horizontalArrangement = apart, verticalArrangement = apart) { buttons() }
    }
}

/** Read aloud as [name] by a screen reader, for a control that shows only a sign. */
fun Modifier.spoken(name: String): Modifier = semantics { contentDescription = name }

/** The kinds of push button the desktop's stylesheet has. */
enum class Tone { PLAIN, ACCENT, GO }

/** A push button in the desktop's look: a light surface with a border, or filled in a colour. */
@Composable
fun PushButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    tone: Tone = Tone.PLAIN,
    enabled: Boolean = true,
    checked: Boolean = false,
    sides: Dp = 16.dp,
) {
    val palette = colours
    val (fill, ink, edge) = when {
        !enabled -> Triple(palette.surface, palette.textMuted, palette.border)
        tone == Tone.ACCENT -> Triple(palette.accent, palette.onAccent, palette.accent)
        tone == Tone.GO -> Triple(
            palette.success, if (palette.dark) palette.window else Color.White, palette.success,
        )
        checked -> Triple(palette.accentSubtle, palette.text, palette.accent)
        else -> Triple(palette.surface, palette.text, palette.borderStrong)
    }
    Box(
        modifier
            .clip(RoundedCornerShape(4.dp))
            .background(fill)
            .border(BorderStroke(1.dp, edge), RoundedCornerShape(4.dp))
            .clickable(enabled = enabled, onClick = onClick)
            .defaultMinSize(minHeight = 40.dp)
            .padding(horizontal = sides, vertical = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text,
            color = ink,
            fontSize = 14.sp,
            fontWeight = if (tone == Tone.PLAIN) FontWeight.Normal else FontWeight.SemiBold,
        )
    }
}

/** A number with − and + beside it, as a spin box; greyed and still when not [enabled]. */
@Composable
fun Stepper(
    value: String,
    onLess: () -> Unit,
    onMore: () -> Unit,
    lessDescription: String,
    moreDescription: String,
    width: Dp = 64.dp,
    enabled: Boolean = true,
) {
    val palette = colours
    Row(
        Modifier
            .clip(RoundedCornerShape(4.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(4.dp)),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        StepperEnd("−", lessDescription, onLess, enabled)
        Text(
            value,
            Modifier.width(width),
            color = if (enabled) palette.text else palette.textMuted,
            fontSize = 14.sp,
            textAlign = TextAlign.Center,
        )
        StepperEnd("+", moreDescription, onMore, enabled)
    }
}

@Composable
private fun StepperEnd(sign: String, description: String, onClick: () -> Unit, enabled: Boolean) {
    Box(
        Modifier
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = description }
            .size(40.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(sign, color = if (enabled) colours.textSecondary else colours.textMuted, fontSize = 18.sp)
    }
}

/** A check box with its words, in the accent colour when ticked. */
@Composable
fun CheckRow(text: String, checked: Boolean, onChange: (Boolean) -> Unit, enabled: Boolean = true) {
    val palette = colours
    Row(
        Modifier
            .clip(RoundedCornerShape(4.dp))
            .clickable(enabled = enabled) { onChange(!checked) }
            .padding(end = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Checkbox(
            checked = checked,
            onCheckedChange = onChange,
            enabled = enabled,
            colors = CheckboxDefaults.colors(
                checkedColor = palette.accent,
                checkmarkColor = palette.onAccent,
                uncheckedColor = palette.borderStrong,
                disabledUncheckedColor = palette.border,
            ),
        )
        Text(text, color = if (enabled) palette.text else palette.textMuted, fontSize = 14.sp)
    }
}

/**
 * A choice from a list, as the desktop's combo box: the chosen item, opening the others; greyed
 * and closed when not [enabled].
 */
@Composable
fun Choice(
    items: List<String>,
    chosen: Int,
    onChoose: (Int) -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    var open by remember { mutableStateOf(false) }
    val palette = colours
    Box(modifier) {
        Row(
            Modifier
                .clip(RoundedCornerShape(4.dp))
                .background(palette.surface)
                .border(1.dp, palette.border, RoundedCornerShape(4.dp))
                .clickable(enabled = enabled) { open = true }
                .defaultMinSize(minHeight = 40.dp)
                .padding(horizontal = 12.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            // As wide as the widest item, whichever is chosen, so the controls around it do not
            // move (or wrap onto another line) when the choice changes. The others are laid out
            // unseen and hidden from screen readers. Items too wide for the screen end in an
            // ellipsis, so that the arrow stays in sight.
            Box(Modifier.weight(1f, fill = false)) {
                items.forEachIndexed { index, item ->
                    val shown = index == chosen
                    Text(
                        item,
                        if (shown) Modifier else Modifier.alpha(0f).clearAndSetSemantics {},
                        color = if (enabled) palette.text else palette.textMuted,
                        fontSize = 14.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            DropArrow(if (enabled) palette.textSecondary else palette.textMuted, Modifier.padding(start = 10.dp))
        }
        DropdownMenu(open && enabled, onDismissRequest = { open = false }) {
            items.forEachIndexed { index, item ->
                DropdownMenuItem(
                    text = { Text(item, color = palette.text) },
                    onClick = {
                        open = false
                        onChoose(index)
                    },
                )
            }
        }
    }
}

/** The arrow of a choice that opens a list: a chevron pointing down, drawn, not a letter. */
@Composable
private fun DropArrow(colour: Color, modifier: Modifier = Modifier) {
    androidx.compose.foundation.Canvas(modifier.size(12.dp)) {
        val arm = 3.5.dp.toPx()
        val stroke = 1.6.dp.toPx()
        val tip = androidx.compose.ui.geometry.Offset(center.x, center.y + arm / 2)
        drawLine(colour, androidx.compose.ui.geometry.Offset(center.x - arm, center.y - arm / 2), tip, stroke, androidx.compose.ui.graphics.StrokeCap.Round)
        drawLine(colour, tip, androidx.compose.ui.geometry.Offset(center.x + arm, center.y - arm / 2), stroke, androidx.compose.ui.graphics.StrokeCap.Round)
    }
}

/** A page's title, as the desktop's: large and semibold. A phone shows it in its top bar instead. */
@Composable
fun PageTitle(text: String, modifier: Modifier = Modifier) {
    if (LocalCompact.current) return
    Text(text, modifier, color = colours.text, fontSize = 26.sp, fontWeight = FontWeight.SemiBold)
}

/** A row from left to right in every language, as keys, pitches, sung words and pages of music go. */
@Composable
fun MusicRow(modifier: Modifier = Modifier, spacing: Dp = 0.dp, content: @Composable RowScope.() -> Unit) =
    CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {
        Row(modifier, Arrangement.spacedBy(spacing), Alignment.CenterVertically, content)
    }

/** A page's margins: the desktop's on a tablet, narrower on a phone. */
@Composable
fun Modifier.pagePadding(): Modifier =
    if (LocalCompact.current) padding(horizontal = 16.dp, vertical = 12.dp)
    else padding(horizontal = 30.dp, vertical = 22.dp)
