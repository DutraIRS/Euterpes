package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/** How far the stick swings each way, in degrees, as the desktop's pendulum.py. */
private const val SWING_DEGREES = 28f

/**
 * The Metronome page, as on the desktop: the pendulum, the tempo, and the controls under it; on a
 * phone on its side, too low for that, the controls beside it.
 */
@Composable
fun MetronomePage(state: AppState) {
    if (LocalLow.current) {
        Row(Modifier.fillMaxSize().pagePadding(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            Beat(state, Modifier.weight(1f).fillMaxHeight())
            Column(
                Modifier.weight(1.4f).fillMaxHeight().verticalScroll(rememberScrollState()),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) { Controls(state) }
        }
    } else {
        Column(Modifier.fillMaxSize().pagePadding(), horizontalAlignment = Alignment.CenterHorizontally) {
            Beat(state, Modifier.weight(1f).fillMaxWidth())
            Controls(state)
        }
    }
}

/** The beat in the view chosen: the pendulum, or one of the others. */
@Composable
private fun Beat(state: AppState, modifier: Modifier) {
    if (state.beatView == BeatView.PENDULUM) Pendulum(state, modifier) else BeatShown(state, state.beatView, modifier)
}

/** The tempo and everything the metronome can be set to. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Controls(state: AppState) {
    val palette = colours
    Text(
        stringResource(R.string.per_minute, state.perMinute),
        color = palette.text,
        fontSize = 56.sp,
        fontWeight = FontWeight.Bold,
    )
    Text(state.tempoWord, color = palette.textSecondary, fontSize = 15.sp)
    Spacer(Modifier.height(10.dp))
    val slower = stringResource(R.string.slower)
    val faster = stringResource(R.string.faster)
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        PushButton("−", { state.changePerMinute(state.perMinute - 1) }, Modifier.semantics { contentDescription = slower })
        Slider(
            value = state.perMinute.toFloat(),
            onValueChange = { state.changePerMinute(it.roundToInt(), restart = false) },
            onValueChangeFinished = { state.changePerMinute(state.perMinute) },
            valueRange = AppState.SLOWEST.toFloat()..AppState.FASTEST.toFloat(),
            modifier = Modifier.weight(1f).padding(horizontal = 12.dp),
            colors = SliderDefaults.colors(
                thumbColor = palette.accent,
                activeTrackColor = palette.accent,
                inactiveTrackColor = palette.borderStrong,
            ),
        )
        PushButton("+", { state.changePerMinute(state.perMinute + 1) }, Modifier.semantics { contentDescription = faster })
    }
    Spacer(Modifier.height(10.dp))
    // One row on a tablet; on a phone the controls wrap onto two.
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        val level = Modifier.align(Alignment.CenterVertically)
        Row(level, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(stringResource(R.string.beats_per_bar), color = palette.text, fontSize = 14.sp)
            Stepper(
                state.beatsPerBar.toString(),
                { state.changeBeats(state.beatsPerBar - 1) },
                { state.changeBeats(state.beatsPerBar + 1) },
                stringResource(R.string.fewer_beats),
                stringResource(R.string.more_beats),
                width = 40.dp,
            )
        }
        Box(level) { CheckRow(stringResource(R.string.accent_first), state.accentFirst, state::changeAccent) }
        Row(level, verticalAlignment = Alignment.CenterVertically) {
            Text(stringResource(R.string.show_beat), color = palette.text, fontSize = 14.sp)
            Spacer(Modifier.width(8.dp))
            Choice(
                BeatView.entries.map { stringResource(it.label) },
                state.beatView.ordinal,
                { state.chooseBeatView(BeatView.entries[it]) },
            )
        }
        PushButton(stringResource(R.string.tap), { state.tapTempo() }, level)
        PushButton(
            stringResource(if (state.metronomeOn) R.string.stop_short else R.string.start),
            { state.setMetronome(!state.metronomeOn) },
            level,
            tone = Tone.ACCENT,
        )
    }
    Spacer(Modifier.height(10.dp))
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        val level = Modifier.align(Alignment.CenterVertically)
        Row(level, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(stringResource(R.string.count_in), color = palette.text, fontSize = 14.sp)
            Stepper(
                if (state.countIn == 0) {
                    stringResource(R.string.off)
                } else {
                    pluralStringResource(R.plurals.bars, state.countIn, state.countIn)
                },
                { state.changeCountIn(state.countIn - 1) },
                { state.changeCountIn(state.countIn + 1) },
                stringResource(R.string.fewer_bars),
                stringResource(R.string.more_bars),
            )
        }
        Box(level) { CheckRow(stringResource(R.string.behind_score), state.behindScore, state::showBehindScore) }
        if (state.behindScore) BehindScoreSize(state)
    }
    Spacer(Modifier.height(4.dp))
    if (state.behindScore && !state.metronomeOn) { // switched on, yet not to be seen
        Text(stringResource(R.string.behind_score_hint), color = palette.textSecondary, fontSize = 13.sp, textAlign = TextAlign.Center)
    }
    Text(stringResource(R.string.metronome_with_score), color = palette.textSecondary, fontSize = 13.sp, textAlign = TextAlign.Center)
    val hint = if (state.beatView == BeatView.PENDULUM) R.string.metronome_hint else R.string.beat_view_hint
    Text(stringResource(hint), color = palette.textMuted, fontSize = 13.sp, textAlign = TextAlign.Center)
}

/** How big the metronome behind the score is, from a fifth of the view to all of it. */
@Composable
private fun BehindScoreSize(state: AppState) {
    val palette = colours
    val name = stringResource(R.string.behind_score_size)
    Row(verticalAlignment = Alignment.CenterVertically) {
        Slider(
            value = state.behindScoreSize.toFloat(),
            onValueChange = { state.changeBehindScoreSize(it.roundToInt()) },
            valueRange = GHOST_SMALLEST.toFloat()..GHOST_LARGEST.toFloat(),
            modifier = Modifier.width(160.dp).semantics { contentDescription = name },
            colors = SliderDefaults.colors(
                thumbColor = palette.accent,
                activeTrackColor = palette.accent,
                inactiveTrackColor = palette.borderStrong,
            ),
        )
        Spacer(Modifier.width(8.dp))
        Text("${state.behindScoreSize} %", Modifier.width(48.dp), color = palette.textSecondary, fontSize = 14.sp)
    }
}

/**
 * The pendulum: a body, a stick swinging about a pivot near its foot, and a weight that sits
 * higher for slower tempos. Drag the stick to set the tempo: it stays silent while held and
 * starts beating from where it is let go. A tap on a swinging stick stops it.
 */
@Composable
private fun Pendulum(state: AppState, modifier: Modifier) {
    val palette = colours
    var held by remember { mutableStateOf(false) }
    var heldAngle by remember { mutableFloatStateOf(0f) }
    var box by remember { mutableStateOf(Rect.Zero) }

    fun pivot() = pivotIn(box)
    fun length() = stickIn(box)
    fun angleAt(point: Offset): Float {
        val p = pivot()
        val lean = Math.toDegrees(atan2((point.x - p.x).toDouble(), (p.y - point.y).toDouble())).toFloat()
        return lean.coerceIn(-SWING_DEGREES, SWING_DEGREES)
    }
    fun tempoAt(point: Offset): Int { // the inverse of where the weight is drawn
        val along = (pivot().y - point.y) / length()
        val share = ((0.85f - along) / 0.6f).coerceIn(0f, 1f)
        return (AppState.SLOWEST + share * (AppState.FASTEST - AppState.SLOWEST)).roundToInt()
    }

    Canvas(
        modifier
            .padding(vertical = 8.dp)
            .pointerInput(Unit) {
                awaitEachGesture {
                    val down = awaitFirstDown()
                    // The stick is taken near the middle; a swipe elsewhere turns the page.
                    val reach = max(40.dp.toPx(), box.width * 0.18f)
                    val near = box.contains(down.position) && abs(down.position.x - box.center.x) < reach
                    var moved = false
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        if (!moved && (change.position - down.position).getDistance() > viewConfiguration.touchSlop) {
                            if (!near) return@awaitEachGesture
                            moved = true
                            held = true
                            if (state.metronomeOn) state.setMetronome(false) // silent while held
                        }
                        if (moved) {
                            heldAngle = angleAt(change.position)
                            state.changePerMinute(tempoAt(change.position), restart = false)
                            change.consume()
                        }
                        if (near) change.consume()
                    }
                    if (moved) {
                        state.swingSide = if (heldAngle < 0f) -1f else 1f
                        held = false
                        heldAngle = 0f
                        state.setMetronome(true) // beats from the release, at the tempo dragged to
                    } else if (state.metronomeOn && box.contains(down.position)) {
                        state.setMetronome(false) // a tap on the swinging stick stops it
                    }
                }
            },
    ) {
        val swing = state.swing // read while drawing: each frame repaints, nothing is composed again
        val side0 = min(size.width / 0.8f, size.height)
        val width = side0 * 0.8f
        val height = side0
        box = Rect(Offset((size.width - width) / 2, (size.height - height) / 2), Size(width, height))
        val angle = if (held) heldAngle else leanOf(swing, state.swingSide)
        drawPendulum(palette, box, swing, angle, state.perMinute)
    }
}

/** Where the stick turns, in the box the pendulum is drawn in. */
private fun pivotIn(box: Rect) = Offset(box.center.x, box.top + box.height * 0.8f)

/** How long the stick is, in the box the pendulum is drawn in. */
private fun stickIn(box: Rect) = box.height * 0.72f

/** How far the stick leans, in degrees: to [side] on the first click, upright at rest. */
fun leanOf(swing: Swing?, side: Float): Float =
    if (swing == null) 0f else side * SWING_DEGREES * cos(PI * swing.beats).toFloat()

/** The pendulum in a box, its stick at an angle in degrees, its weight where the tempo has it. */
fun DrawScope.drawPendulum(palette: Palette, box: Rect, swing: Swing?, angle: Float, perMinute: Int) {
    val (left, top) = box.topLeft
    val (width, height) = box.size
    // The body: a tapering box, its ticks down the middle.
    val body = Path().apply {
        moveTo(left + width * 0.36f, top)
        lineTo(left + width * 0.64f, top)
        lineTo(left + width, top + height)
        lineTo(left, top + height)
        close()
    }
    drawPath(body, palette.surfaceAlt)
    drawPath(body, palette.borderStrong, style = Stroke(max(1f, width / 90f)))
    val centre = left + width / 2
    for (step in 0 until 9) {
        val y = top + height * (0.14f + step * 0.06f)
        drawLine(palette.textMuted, Offset(centre - 4.dp.toPx(), y), Offset(centre + 4.dp.toPx(), y), 1f)
    }
    // The stick, its weight and the pivot.
    val pivot = pivotIn(box)
    val length = stickIn(box)
    val radians = Math.toRadians(angle.toDouble())
    val tip = Offset(pivot.x + length * sin(radians).toFloat(), pivot.y - length * cos(radians).toFloat())
    val thick = max(1.6f, length / 55f)
    drawLine(palette.text, pivot, tip, thick, StrokeCap.Round)
    val share = ((perMinute - AppState.SLOWEST).toFloat() / (AppState.FASTEST - AppState.SLOWEST)).coerceIn(0f, 1f)
    val along = length * (0.85f - 0.6f * share)
    val weight = Offset(pivot.x + along * sin(radians).toFloat(), pivot.y - along * cos(radians).toFloat())
    val fresh = swing != null && swing.beats - floor(swing.beats) < 0.25
    val weightColour = if (swing != null && swing.accent && fresh) palette.accent else palette.textSecondary
    val w = max(3f, length / 9f)
    rotate(angle, weight) {
        drawRoundRect(
            weightColour,
            Offset(weight.x - w * 0.7f, weight.y - w * 0.5f),
            Size(w * 1.4f, w),
            CornerRadius(2.dp.toPx()),
        )
    }
    drawCircle(palette.text, thick * 1.4f, pivot)
    // The beat in the bar, under the pivot, flashing as it clicks.
    if (swing != null) {
        val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = android.graphics.Paint.Align.CENTER
            textSize = max(10f, height * 0.16f * 0.55f)
            isFakeBoldText = true
            color = (if (swing.accent && fresh) palette.accent else if (fresh) palette.text else palette.textSecondary)
                .toArgb()
        }
        drawContext.canvas.nativeCanvas.drawText(swing.beat.toString(), centre, top + height * 0.95f, paint)
    }
}

/** How far the icon's rod swings each way, in degrees: within the body's walls. */
private const val ICON_LEAN = 14f

/** The icon's rod, from the pivot, in units of its 20-unit square: its tip stays in the body. */
private const val ICON_ROD = 9.6f

/**
 * The metronome icon on a 20-unit square, after the desktop's (euterpes/ui/icons.py): the body
 * and its base line, and a pendulum as the Metronome page draws it, a slim rod with a solid
 * weight that turns with it. While the metronome ticks the rod swings from side to side with
 * the clicks, the weight lighting on the first beat of a bar; at rest it stands upright.
 */
@Composable
fun MetronomeIcon(state: AppState, tint: Color, size: Dp = 20.dp) {
    val palette = colours
    Canvas(Modifier.size(size)) {
        val unit = this.size.width / 20f
        val line = 1.54f * unit
        fun at(x: Float, y: Float) = Offset(x * unit, y * unit)
        val body = Path().apply {
            moveTo(7.2f * unit, 2.5f * unit)
            lineTo(12.8f * unit, 2.5f * unit)
            lineTo(16.5f * unit, 17.5f * unit)
            lineTo(3.5f * unit, 17.5f * unit)
            close()
        }
        drawPath(body, tint, style = Stroke(line, join = StrokeJoin.Round))
        drawLine(tint, at(4.4f, 14.2f), at(15.6f, 14.2f), line, StrokeCap.Round)
        // Read while drawing, not composing: each frame repaints the stick and nothing else.
        val swing = state.swing
        // The same side as the Metronome page's pendulum, so the two swing together.
        val angle = if (swing == null) 0f else state.swingSide * ICON_LEAN * cos(PI * swing.beats).toFloat()
        val radians = Math.toRadians(angle.toDouble())
        val pivot = at(10f, 15f)
        fun along(share: Float) = Offset(
            pivot.x + ICON_ROD * unit * share * sin(radians).toFloat(),
            pivot.y - ICON_ROD * unit * share * cos(radians).toFloat(),
        )
        drawLine(tint, pivot, along(1f), line * 0.7f, StrokeCap.Round)
        drawCircle(tint, line * 0.75f, pivot)
        val fresh = swing != null && swing.beats - floor(swing.beats) < 0.25
        val weight = along(0.6f)
        rotate(angle, weight) {
            drawRoundRect(
                if (swing != null && swing.accent && fresh) palette.accent else tint,
                Offset(weight.x - 1.8f * unit, weight.y - 1.1f * unit),
                Size(3.6f * unit, 2.2f * unit),
                CornerRadius(0.6f * unit),
            )
        }
    }
}
