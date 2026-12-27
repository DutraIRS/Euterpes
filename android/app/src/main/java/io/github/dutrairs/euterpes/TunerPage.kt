package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.max
import kotlin.math.roundToInt

/** The instruments the tuner knows, as the desktop lists them: "Any note" first. */
private val Instruments = listOf(
    "chromatic" to R.string.any_note,
    "guitar" to R.string.guitar,
    "bass" to R.string.bass,
    "ukulele" to R.string.ukulele,
    "violin" to R.string.violin,
    "viola" to R.string.viola,
    "cello" to R.string.cello,
)

/** Wide enough for the step buttons to stand at the dial's sides, as on the desktop. */
private val SIDES_FROM = 640.dp

/** How tall the dial is on a phone on its side, for its card to be whole there. */
private val LOW_DIAL = 170.dp

/**
 * The Tuner, as on the desktop, in three cards: the dial with its step buttons, the goal note and
 * A4; the reference tone and what is being tuned; and how the tuning went over the session. On a
 * phone on its side the dial stays in sight, and the other two scroll beside it.
 */
@Composable
fun TunerPage(state: AppState) {
    if (LocalLow.current) {
        Row(Modifier.fillMaxSize()) {
            Cards(Modifier.weight(1f)) { DialCard(state) }
            Cards(Modifier.weight(1f)) { OtherCards(state) }
        }
    } else {
        Cards(Modifier.fillMaxSize()) {
            DialCard(state)
            OtherCards(state)
        }
    }
}

/** A column of cards, which scrolls. */
@Composable
private fun Cards(modifier: Modifier, content: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier.verticalScroll(rememberScrollState()).pagePadding(),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(10.dp),
        content = content,
    )
}

/** The cards after the dial's, and where what the microphone hears goes. */
@Composable
private fun OtherCards(state: AppState) {
    ToneCard(state)
    ChartCard(state)
    Text(
        stringResource(R.string.tuner_private),
        color = colours.textMuted,
        fontSize = 12.sp,
        textAlign = TextAlign.Center,
    )
}

/** A card of the page: a bordered surface, no wider than reads comfortably. */
@Composable
private fun Card(content: @Composable ColumnScope.() -> Unit) {
    val palette = colours
    val round = RoundedCornerShape(8.dp)
    Column(
        Modifier
            .widthIn(max = 1040.dp)
            .fillMaxWidth()
            .clip(round)
            .background(palette.surface)
            .border(1.dp, palette.border, round)
            .padding(horizontal = 12.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        content = content,
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DialCard(state: AppState) {
    val palette = colours
    val listen = stringResource(if (state.listening) R.string.stop_listening else R.string.listen)
    val down = listOf(-12 to stringResource(R.string.octave_down_step), -1 to stringResource(R.string.semitone_down))
    val up = listOf(1 to stringResource(R.string.semitone_up), 12 to stringResource(R.string.octave_up_step))

    @Composable
    fun steps(pair: List<Pair<Int, String>>) {
        for ((semitones, name) in pair) {
            StepButton(semitones, name) { state.chooseTone(state.toneMidi + semitones) }
        }
    }

    // The box's own maxWidth keeps the old density for a change of display size alone.
    val density = LocalDensity.current
    Card {
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            if (with(density) { constraints.maxWidth.toDp() } >= SIDES_FROM) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    steps(down)
                    TunerDial(state, listen, Modifier.weight(1f), 340.dp)
                    steps(up)
                }
            } else {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    TunerDial(state, listen, Modifier.fillMaxWidth(), if (LocalLow.current) LOW_DIAL else 300.dp)
                    Row(
                        Modifier.padding(top = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) { steps(down + up) }
                }
            }
        }
        FlowRow(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(20.dp, Alignment.CenterHorizontally),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Row(Modifier.align(Alignment.CenterVertically)) {
                CheckRow(stringResource(R.string.goal_note), state.compareChosen, state::changeCompareChosen)
            }
            Row(
                Modifier.align(Alignment.CenterVertically),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                val a4 = named("A4", state.options.noteNames)
                Text(stringResource(R.string.a4, a4), color = palette.text, fontSize = 14.sp)
                Stepper(
                    stringResource(R.string.hz, state.reference),
                    { state.changeReference(state.reference.roundToInt() - 1f) },
                    { state.changeReference(state.reference.roundToInt() + 1f) },
                    stringResource(R.string.a4_lower, a4),
                    stringResource(R.string.a4_higher, a4),
                    width = 80.dp,
                )
            }
        }
    }
}

/** The reference tone: what is being tuned, its strings, and the tone held or struck. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ToneCard(state: AppState) {
    val palette = colours
    Card {
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(stringResource(R.string.tuning_for), Modifier.align(Alignment.CenterVertically), color = palette.text, fontSize = 14.sp)
            Choice(
                Instruments.map { stringResource(it.second) },
                max(Instruments.indexOfFirst { it.first == state.instrument }, 0),
                { state.chooseInstrument(Instruments[it].first) },
            )
            for (string in state.strings[state.instrument].orEmpty()) {
                PushButton(
                    state.noteNames.getOrNull(string.midi)?.firstOrNull() ?: "${string.name}${string.octave}",
                    { state.chooseTone(string.midi) },
                    checked = string.midi == state.toneMidi,
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            PushButton(
                stringResource(if (state.toneOn) R.string.stop_tone else R.string.long_tone),
                state::toggleTone,
                Modifier.widthIn(min = 130.dp).questTarget(state, "tone"),
                tone = Tone.GO,
            )
            PushButton(stringResource(R.string.strike), state::strike, Modifier.widthIn(min = 130.dp))
        }
    }
}

/** How the tuning went over this session. Nothing of it is kept once the app closes. */
@Composable
private fun ChartCard(state: AppState) {
    val palette = colours
    Card {
        Text(
            stringResource(R.string.tuning_evolution),
            color = palette.text,
            fontSize = 16.sp,
            fontWeight = FontWeight.SemiBold,
        )
        TuningChart(state.chart, Modifier.fillMaxWidth().height(170.dp))
        val session = state.session ?: return@Card
        val summary = session.summary
        val drift = when {
            summary.trend < 0 -> stringResource(R.string.going_flat, -summary.drift)
            summary.trend > 0 -> stringResource(R.string.going_sharp, summary.drift)
            else -> stringResource(R.string.steady)
        }
        Text(
            stringResource(
                R.string.session_text,
                stringResource(if (session.last) R.string.last_session else R.string.this_session),
                max(summary.minutes, 0.1),
                (summary.share * 100).roundToInt(),
                drift,
            ),
            color = palette.textSecondary,
            fontSize = 14.sp,
            textAlign = TextAlign.Center,
        )
    }
}
