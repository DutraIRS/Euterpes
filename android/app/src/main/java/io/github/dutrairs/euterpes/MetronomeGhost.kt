package io.github.dutrairs.euterpes

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.graphicsLayer
import kotlin.math.min

/** How big the metronome behind the score may be, in hundredths of what fits in the view. */
const val GHOST_SMALLEST = 20
const val GHOST_LARGEST = 100

/** How strongly it is drawn: seen in the corner of the eye, read past. */
private const val FAINT = 0.24f

/** How wide each view is for its height, as the desktop's (euterpes/ui/metronome_ghost.py). */
private fun aspectOf(view: BeatView) = when (view) {
    BeatView.PENDULUM -> 0.8f
    BeatView.BAR -> 2.4f
    BeatView.BALL -> 4f
    BeatView.CIRCLE -> 1f
    BeatView.POLYGON -> 1f
}

/** Where the metronome is drawn in a view of this size: in its middle, [percent] of what fits. */
fun ghostBox(view: BeatView, size: Size, percent: Int): Rect {
    val aspect = aspectOf(view)
    val height = min(size.height, size.width / aspect) * percent / 100
    val shown = Size(height * aspect, height)
    return Rect(Offset((size.width - shown.width) / 2, (size.height - shown.height) / 2), shown)
}

/**
 * The metronome behind the score's notes, pale and large, while it ticks: over the paper and under
 * the music, in the look chosen on the Metronome page. The swing is read while drawing, so a frame
 * draws this again and nothing else; it is made faint as a whole, so its parts do not show through
 * each other.
 */
@Composable
fun MetronomeGhost(state: AppState, score: Palette, modifier: Modifier) {
    val ticking by remember(state) { derivedStateOf { state.metronomeOn && state.swing != null } }
    if (!state.behindScore || !ticking) return
    val palette = remember(score) { score.copy(borderStrong = score.textSecondary) } // drawn faint
    Canvas(modifier.graphicsLayer { alpha = FAINT }) {
        val view = state.beatView
        val swing = state.swing
        val box = ghostBox(view, size, state.behindScoreSize)
        if (view == BeatView.PENDULUM) {
            drawPendulum(palette, box, swing, leanOf(swing, state.swingSide), state.perMinute)
        } else {
            drawBeat(view, palette, box.topLeft, box.size, swing, state.beatsPerBar)
        }
    }
}
