package io.github.dutrairs.euterpes

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.changedToDown
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The tabs over the Practice page: the piece, and the games played apart from it. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PracticeTabs(practice: PracticeRun) {
    val games = practice.games
    FlowRow( // on two lines where one is too short: a tab out of sight is not found
        Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        PracticeTab(stringResource(R.string.page_practice), games.kind == null) { practice.showGame(null) }
        if (games.words.isNotEmpty()) { // the games' names come from the core, in its languages
            PracticeTab(games.word("rhythm"), games.kind == Games.RHYTHM) { practice.showGame(Games.RHYTHM) }
            PracticeTab(games.word("sight"), games.kind == Games.SIGHT) { practice.showGame(Games.SIGHT) }
            PracticeTab(games.word("dictation"), games.kind == Games.DICTATION) { practice.showGame(Games.DICTATION) }
        }
    }
}

/** One of the Practice page's tabs, which a screen reader names as a tab, and the one shown. */
@Composable
private fun PracticeTab(text: String, shown: Boolean, onClick: () -> Unit) {
    PushButton(
        text,
        onClick,
        Modifier.semantics {
            role = Role.Tab
            selected = shown
        },
        checked = shown,
    )
}

/**
 * A game, as on the desktop: its bars, what makes them (the level, how many bars, the tempo, the
 * clef), Listen, New and Start, and how the run went. The rhythm is tapped on the Tap pad (or any
 * key of the input: the pitch never counts); sight-reading is played on the piano or the input.
 * On a phone held upright the choices fold away under Options, leaving the bars room.
 */
@Composable
fun GamePage(state: AppState, practice: PracticeRun) {
    val games = practice.games
    val compact = LocalCompact.current
    val beside = LocalLow.current
    val folds = compact && !beside
    var options by remember { mutableStateOf(false) }
    BackHandler(enabled = folds && options) { options = false } // Back closes the panel
    LaunchedEffect(practice.running) { if (practice.running) options = false } // the pad, for the run
    val choices = @Composable {
        Column(
            // A tablet has room for every choice under a few bars; a phone scrolls them.
            Modifier.fillMaxWidth().panel(if (compact) 280.dp else 400.dp).padding(horizontal = 12.dp, vertical = 6.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            GameChoices(practice)
        }
    }
    ScoreAndTools(
        heading = { PracticeTabs(practice) },
        score = {
            ScoreView(
                state,
                Modifier.weight(1f).fillMaxWidth(),
                overlay = gameOverlay(practice),
                shown = games.sheets,
                view = games.view,
            )
        },
        tools = {
            if (!beside && (!folds || options)) choices()
            GameButtons(practice, folds, options) { options = !options }
            GameOutcome(practice)
            if (beside) choices()
        },
        foot = {
            if (!folds || !options) { // the open panel takes their place, leaving the bars room
                when {
                    games.kind == Games.RHYTHM -> GameTap(practice)
                    practice.pianoShown -> Piano(practice, Modifier.fillMaxWidth().height(if (compact) 110.dp else 130.dp))
                }
            }
        },
    )
}

/** A run's marks and the cursor, and the cursor of the bars heard, on the game's bars. */
@Composable
private fun gameOverlay(practice: PracticeRun): ScoreOverlay {
    val games = practice.games
    return pictureOverlay(
        practice.picture,
        practice.look,
        shown = { practice.shown },
        frame = { practice.frame },
        cursor = {
            when {
                games.listening -> games.position.coerceAtLeast(0f)
                practice.shown -> practice.position.coerceAtLeast(0f)
                else -> null
            }
        },
        following = { practice.running || games.listening },
        withBars = false, // the length bars are the piece's
    )
}

/** What makes the bars, and how they are played. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun GameChoices(practice: PracticeRun) {
    val games = practice.games
    val idle = !practice.running && games.choosable // not while the game's choices are on their way
    val less = stringResource(R.string.less)
    val more = stringResource(R.string.more_of)
    if (games.levels.isNotEmpty()) {
        Choice(
            games.levels.map { it.second },
            (games.level - 1).coerceIn(0, games.levels.size - 1),
            { games.chooseLevel(games.levels[it].first) },
            Modifier.fillMaxWidth(),
            enabled = idle,
        )
    }
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Named(games.word("bars")) {
            Stepper("${games.bars}", { games.chooseBars(games.bars - 1) }, { games.chooseBars(games.bars + 1) }, less, more, width = 40.dp, enabled = idle)
        }
        Named(games.word("tempo")) {
            Stepper("${games.tempo}", { games.chooseTempo(games.tempo - GAME_TEMPO_STEP) }, { games.chooseTempo(games.tempo + GAME_TEMPO_STEP) }, less, more, width = 48.dp, enabled = idle)
        }
        if (games.clefs.isNotEmpty()) {
            Choice(
                games.clefs.map { it.second },
                games.clefs.indexOfFirst { it.first == games.clef }.coerceAtLeast(0),
                { games.chooseClef(games.clefs[it].first) },
                enabled = idle,
            )
        }
        CheckRow(games.word("beat"), games.beat, { games.beat = it }, enabled = idle)
        if (games.kind == Games.SIGHT) {
            CheckRow(stringResource(R.string.piano), practice.pianoShown, { practice.pianoShown = it })
        }
    }
    Section(R.string.practice_input) { InputChoices(practice) }
}

@Composable
internal fun Named(name: String, content: @Composable () -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(name, color = colours.text, fontSize = 14.sp)
        content()
    }
}

/** Listen, New and Start (Stop while a run goes on), and Options on a phone. */
@Composable
private fun GameButtons(practice: PracticeRun, compact: Boolean, options: Boolean, toggle: () -> Unit) {
    val games = practice.games
    val ready = games.sheets != null
    Row(
        Modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 8.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        PushButton(
            games.word(if (practice.running) "stop" else "start"),
            { if (practice.running) practice.stop() else practice.start() },
            tone = Tone.GO,
            enabled = ready,
        )
        PushButton(
            games.word(if (games.listening) "stop" else "listen"),
            games::listen,
            enabled = ready && !practice.running,
            checked = games.listening,
        )
        PushButton(
            games.word(if (games.kind == Games.RHYTHM) "new_rhythm" else "new_bars"),
            games::newBars,
            enabled = !practice.running && games.choosable,
        )
        if (compact) PushButton(stringResource(R.string.options), toggle, checked = options)
    }
}

/** How the run went: its share right and the counts, and what to do next once it ended. */
@Composable
private fun GameOutcome(practice: PracticeRun) {
    val games = practice.games
    val summary = practice.summary
    if (summary.expected == 0) return
    val palette = colours
    val result = games.result
    Column(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 2.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("${summary.accuracy} %", color = palette.text, fontSize = 24.sp, fontWeight = FontWeight.Bold)
            practice.last?.takeIf { practice.running }?.let {
                Text(lastText(it), color = verdictColour(it.verdict, palette), fontSize = 14.sp)
            }
        }
        Counts(summary)
        if (result != null) {
            Text(
                games.word(if (result.perfect) "perfect" else "again"),
                color = palette.textSecondary,
                fontSize = 13.sp,
                textAlign = TextAlign.Center,
            )
        }
    }
}

/**
 * The Tap pad of the rhythm game: held for each note's length, as a key is. Each finger that
 * comes down is a new note, as each key press is on the desktop; the pad let go of, or taken
 * away while held, lets go of its note.
 */
@Composable
private fun GameTap(practice: PracticeRun) {
    val palette = colours
    Box(
        Modifier
            .fillMaxWidth()
            .height(96.dp)
            .padding(horizontal = 12.dp, vertical = 8.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(palette.accent)
            .pointerInput(Unit) {
                var holding = false // the pad's own note, not a B4 held on a MIDI keyboard
                fun up() {
                    if (!holding) return
                    holding = false
                    practice.release(Games.TAP_PITCH)
                }
                fun down() {
                    up()
                    holding = true
                    practice.press(Games.TAP_PITCH)
                }
                try {
                    awaitEachGesture {
                        awaitFirstDown()
                        down()
                        do {
                            val event = awaitPointerEvent()
                            if (event.changes.any { it.changedToDown() }) down()
                        } while (event.changes.any { it.pressed })
                        up()
                    }
                } finally {
                    up()
                }
            },
        contentAlignment = Alignment.Center,
    ) {
        Text(practice.games.word("tap"), color = palette.onAccent, fontSize = 22.sp, fontWeight = FontWeight.Bold)
    }
}

/** How far a tap of − or + moves a game's tempo, in beats a minute. */
private const val GAME_TEMPO_STEP = 2
