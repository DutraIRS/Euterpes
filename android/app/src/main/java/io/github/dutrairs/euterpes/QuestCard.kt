package io.github.dutrairs.euterpes

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.pointerInput

import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlin.math.PI
import kotlin.math.sin

/** How often the open chapter's value is read, as the desktop reads its window. */
private const val POLL = 400L

/** The outline's pulses before it holds still, and how long one lasts, as the desktop's. */
private const val PULSES = 4
private const val PULSE_MS = 1300

/**
 * The adventure over the whole window: an outline round the control to use, and the card, as the
 * desktop's (euterpes/ui/quest_card.py). Neither takes the touches meant for the app: the card
 * stands at the end of the screen away from the control, and folds to its task to make room.
 */
@Composable
fun QuestLayer(state: AppState) {
    val quest = state.quest
    val card = quest.card ?: return
    LaunchedEffect(card.chapter) {
        if (card.chapter.isEmpty()) return@LaunchedEffect
        while (true) {
            quest.check()
            delay(POLL)
        }
    }
    LaunchedEffect(card.chapter, state.page) { quest.prepare(card.chapter) }
    LaunchedEffect(state.compact) { quest.reword() }
    val target = quest.target()?.let { quest.targets[it] }
    Spotlight(target, card.chapter)
    BoxWithConstraints(Modifier.fillMaxSize().safeDrawingPadding().imePadding()) {
        val compact = LocalCompact.current
        val density = LocalDensity.current
        val most = maxHeight * if (LocalLow.current) 0.7f else 0.6f
        // Away from the control: a phone's card goes to the top when it stands low in the
        // window; a tablet's stays in a lower corner, the other one when the control is under
        // it, as on the desktop.
        val low = with(density) { target != null && target.center.y > maxHeight.toPx() * 0.55f }
        val right = with(density) { target != null && target.center.x > maxWidth.toPx() * 0.55f }
        val place = when {
            compact -> if (low) Alignment.TopCenter else Alignment.BottomCenter
            right -> Alignment.BottomStart
            else -> Alignment.BottomEnd
        }
        // Clear of the bars at either end, which the chapters send the reader to, and on a
        // phone of the ribbon that Edit adds over the lower ones.
        val ribbon = with(density) { (quest.targets["ribbon"]?.height ?: 0f).toDp() }
        val clear = when {
            LocalLow.current -> Modifier.padding(start = RAIL_WIDTH + 12.dp, end = 12.dp, top = 52.dp, bottom = 8.dp)
            compact -> Modifier.padding(start = 12.dp, end = 12.dp, top = 56.dp, bottom = 128.dp + ribbon)
            else -> Modifier.padding(start = 112.dp, end = 16.dp, top = 16.dp, bottom = 72.dp)
        }
        // Taken by its title bar and put anywhere: the reader's place is kept for the next chapter.
        var moved by remember { mutableStateOf(Offset.Zero) }
        val room = Offset(constraints.maxWidth.toFloat(), constraints.maxHeight.toFloat())
        Box(
            Modifier
                .align(place)
                .then(if (keyboardShown()) Modifier.padding(8.dp) else clear)
                .offset { androidx.compose.ui.unit.IntOffset(moved.x.toInt(), moved.y.toInt()) },
        ) {
            Card(state, card, most) { by ->
                moved = Offset((moved.x + by.x).coerceIn(-room.x, room.x), (moved.y + by.y).coerceIn(-room.y, room.y))
            }
        }
    }
}

/** Whether the keyboard on the screen is up. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun keyboardShown() = WindowInsets.isImeVisible

/** A gently pulsing outline round a control, then a still one; touches pass through it. */
@Composable
private fun Spotlight(target: androidx.compose.ui.geometry.Rect?, chapter: String) {
    val accent = colours.accent
    val phase = remember { Animatable(0f) }
    LaunchedEffect(chapter, target == null) {
        phase.snapTo(0f)
        phase.animateTo(PULSES.toFloat(), tween(PULSES * PULSE_MS, easing = LinearEasing))
    }
    if (target == null) return
    Canvas(Modifier.fillMaxSize()) {
        val wave = sin(phase.value % 1f * PI).toFloat()
        val reach = (3 + 5 * wave).dp.toPx()
        // Inside the window's edges, so that a control as large as the page shows its outline.
        val left = (target.left - reach).coerceAtLeast(1.dp.toPx())
        val top = (target.top - reach).coerceAtLeast(1.dp.toPx())
        val right = (target.right + reach).coerceAtMost(size.width - 1.dp.toPx())
        val bottom = (target.bottom + reach).coerceAtMost(size.height - 1.dp.toPx())
        drawRoundRect(
            accent.copy(alpha = 1f - 0.45f * wave),
            Offset(left, top),
            Size(right - left, bottom - top),
            CornerRadius(8.dp.toPx()),
            style = Stroke(2.5.dp.toPx()),
        )
    }
}

@Composable
private fun Card(state: AppState, card: QuestCardData, most: androidx.compose.ui.unit.Dp, drag: (Offset) -> Unit) {
    val palette = colours
    val quest = state.quest
    val compact = LocalCompact.current
    val shape = RoundedCornerShape(8.dp)
    // A phone has little room: there a chapter folds to its task, and opens again at a tap.
    var open by remember(card.chapter, card.kind) { mutableStateOf(true) }
    var hint by remember(card.chapter) { mutableStateOf(false) }
    val keyboard = keyboardShown()
    LaunchedEffect(keyboard) { if (keyboard && compact) open = false }
    // Once the reader reaches past it for the task, a phone's card makes room by itself.
    val before = remember(card.chapter) { quest.touches }
    LaunchedEffect(quest.touches) {
        if (compact && card.chapter.isNotEmpty() && quest.touches > before) open = false
    }
    Column(
        Modifier
            .widthIn(max = if (LocalLow.current) 540.dp else if (compact) 460.dp else 384.dp)
            .fillMaxWidth()
            .onGloballyPositioned { quest.cardBounds = it.boundsInRoot() }
            .shadow(10.dp, shape)
            .clip(shape)
            .background(palette.surface)
            .border(1.dp, palette.border, shape),
    ) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(
                card.kicker,
                Modifier
                    .weight(1f)
                    .padding(vertical = 12.dp)
                    .pointerInput(Unit) { detectDragGestures { change, by -> change.consume(); drag(by) } },
                color = palette.textMuted,
                fontSize = 12.sp,
            )
            if (card.chapter.isNotEmpty()) {
                val fold = stringResource(if (open) R.string.quest_fold else R.string.quest_unfold)
                ToolButton("", fold, { open = !open }, drawn = {
                    Text(if (open) "▾" else "▴", color = it, fontSize = 16.sp)
                })
            }
            ToolButton("clear", stringResource(R.string.close), { quest.press(card.close) })
        }
        // A phone on its side is low: the picture stands beside the words, not above them.
        val beside = LocalLow.current && open && !keyboard
        Row(Modifier.heightIn(max = most)) {
            if (beside) Hero(card, Modifier.width(120.dp).fillMaxHeight())
            Column(Modifier.weight(1f)) {
                if (open) {
                    // The story alone scrolls: the task and the buttons are always in sight.
                    Column(Modifier.weight(1f, fill = beside).verticalScroll(rememberScrollState())) {
                        if (!beside && !keyboard) Hero(card, Modifier.fillMaxWidth().height(if (compact) 96.dp else 128.dp))
                        Story(card)
                    }
                }
                Column(
                    Modifier
                        .verticalScroll(rememberScrollState()) // letters so large that these alone fill the card
                        .padding(start = 16.dp, end = 16.dp, top = if (open) 8.dp else 0.dp, bottom = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    if (card.task.isNotEmpty()) Task(card.task)
                    if (open && card.hint.isNotEmpty()) {
                        if (hint) {
                            Text(card.hint, color = palette.textSecondary, fontSize = 13.sp, lineHeight = 18.sp)
                        } else {
                            Text(
                                stringResource(R.string.quest_hint),
                                Modifier.clickable { hint = true }.padding(vertical = 4.dp),
                                color = palette.accent,
                                fontSize = 13.sp,
                            )
                        }
                    }
                    if (open) Buttons(card, quest)
                }
            }
        }
    }
}

/** The chapter's name and what happens in it. */
@Composable
private fun Story(card: QuestCardData) {
    val palette = colours
    Column(
        Modifier.padding(start = 16.dp, end = 16.dp, top = 10.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(card.title, color = palette.text, fontSize = 19.sp, fontWeight = FontWeight.SemiBold)
        for (line in card.story) {
            Text(line, color = palette.textSecondary, fontSize = 14.sp, lineHeight = 20.sp, textAlign = TextAlign.Justify)
        }
    }
}

/** What the reader is to do, set apart from the story. */
@Composable
private fun Task(words: String) {
    val palette = colours
    val accent = palette.accent
    Text(
        words,
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(4.dp))
            .background(palette.accentSubtle)
            .drawBehind { drawRect(accent, size = Size(3.dp.toPx(), size.height)) }
            .padding(horizontal = 12.dp, vertical = 8.dp),
        color = palette.text,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        fontWeight = FontWeight.SemiBold,
    )
}

/** How far the reader has come, and the card's buttons. */
@Composable
private fun Buttons(card: QuestCardData, quest: Quest) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Dots(card.dots)
        Spacer(Modifier.weight(1f))
        card.secondary?.let { (label, button) ->
            PushButton(label, { quest.press(button) })
        }
        card.primary?.let { (label, button) ->
            Spacer(Modifier.width(8.dp))
            PushButton(label, { quest.press(button) }, tone = Tone.ACCENT)
        }
    }
}

/** The card's picture; a tinted panel with the symbol when there is none. */
@Composable
private fun Hero(card: QuestCardData, box: Modifier) {
    val palette = colours
    if (card.picture != null) {
        Image(card.picture, contentDescription = null, box, contentScale = ContentScale.Crop)
        return
    }
    Box(box.background(palette.accentSubtle), contentAlignment = Alignment.Center) {
        Text(card.glyph, color = palette.accent, fontSize = 38.sp)
    }
}

/** One dot per chapter: found (filled), skipped (hollow), current (ringed), to come. */
@Composable
private fun Dots(states: List<String>) {
    val palette = colours
    Row(horizontalArrangement = Arrangement.spacedBy(3.dp), verticalAlignment = Alignment.CenterVertically) {
        for (state in states) {
            val dot = when (state) {
                "found" -> Modifier.size(7.dp).background(palette.accent, CircleShape)
                "current" -> Modifier.size(8.dp).background(palette.accentSubtle, CircleShape).border(1.5.dp, palette.accent, CircleShape)
                "skipped" -> Modifier.size(6.dp).border(1.dp, palette.textMuted, CircleShape)
                else -> Modifier.size(5.dp).background(palette.borderStrong, CircleShape)
            }
            Box(dot)
        }
    }
}
