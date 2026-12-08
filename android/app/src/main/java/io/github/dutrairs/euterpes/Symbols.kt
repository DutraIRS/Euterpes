package io.github.dutrairs.euterpes

import androidx.annotation.StringRes
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * The tabs of the symbols grid, as the desktop's (`euterpes/ui/symbol_picker.py`): a name, and
 * the characters on it.
 */
val SymbolSets: List<Pair<Int, String>> = listOf(
    R.string.symbols_music to "♩♪♫♬♭♮♯°ø‖¦‼†‡§¶",
    R.string.symbols_arrows to "←↑→↓↔↕↗↘↙↖⇐⇒⇑⇓⇄↺↻⟲⟳➜➔▲▼◀▶△▽",
    R.string.symbols_maths to "½⅓¼¾⅔±×÷≈≠≤≥∞√∑∫πΔΩαβγδεθλμσφω%‰²³¹⁰",
    R.string.symbols_text to "–—…«»‹›‘’“”„•·◦★☆✓✗✔✘©®™€£¥¢¿¡№",
    R.string.symbols_letters to "àáâãäåæçèéêëìíîïñòóôõöøœùúûüýÿßÀÉÈÖÜÑÇÅÆŒĄĘŁŃŚŹŻąęłńśźż",
    R.string.symbols_emoji to
        "🎵🎶🎼🎹🎸🎻🎺🎷🥁🪕🎤🎧🎙️🔔🔥✨⭐🌟💫💥❤️🧡💛💚💙💜🖤🤍💔👏🙌👍👎👌✌️🤞💪🙏" +
        "😀😃😄😁😆😅😂🙂😉😊😍🥰😘😎🤩🥳🤔😐😴😢😭😡😱🤯😇🤗🤫🥲😮‍💨" +
        "🌞🌙⚡🌈🌸🌹🍀🎉🎊🎂🏆🥇👑💎🎯🚀⏱️⏳👀🧠🐦🦋🐱🐶",
)

/** Where the emoji are among [SymbolSets]: the grid the palette's ☺ opens on. */
val EMOJI_SET = SymbolSets.indexOfFirst { it.first == R.string.symbols_emoji }

private const val VARIATION = "️"
private const val JOINER = "‍"

/**
 * The characters of a tab as the person sees them, an emoji with its modifiers kept whole: a
 * variation selector stays with the character before it, and a joiner with both its neighbours.
 */
fun symbolCharacters(chars: String): List<String> {
    val found = mutableListOf<String>()
    var at = 0
    while (at < chars.length) {
        val point = chars.codePointAt(at)
        val char = String(Character.toChars(point))
        at += Character.charCount(point)
        if (found.isNotEmpty() && (char == VARIATION || char == JOINER || found.last().endsWith(JOINER))) {
            found[found.lastIndex] = found.last() + char
        } else {
            found += char
        }
    }
    return found
}

/** Tempo words offered, slowest first, as the desktop's. */
val TEMPO_WORDS = listOf("Grave", "Largo", "Adagio", "Andante", "Moderato", "Allegretto", "Allegro", "Vivace", "Presto")

/** A usual crotchet speed for each tempo word, offered when the word is chosen, as the desktop's. */
val TEMPO_SPEEDS = mapOf(
    "Grave" to 40,
    "Largo" to 50,
    "Adagio" to 66,
    "Andante" to 80,
    "Moderato" to 100,
    "Allegretto" to 112,
    "Allegro" to 132,
    "Vivace" to 150,
    "Presto" to 176,
)

/** The metronome numbers the Tempo window takes, as the desktop's. */
val TEMPO_NUMBERS = 20..300

/**
 * The tempo mark as the staff editor takes it, as the desktop's window gives it:
 * `tempo 132 Allegro`, `tempo - Allegro`, `tempo 96`; `tempo -` with neither takes it away.
 */
fun tempoCommand(word: String, perMinute: Int?): String =
    "tempo ${perMinute?.toString() ?: "-"} ${word.trim()}".trimEnd()

/**
 * The grid of symbols and emoji, as the desktop's: its tabs along the top, and a tap on a
 * character gives it to [chosen].
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SymbolGrid(chosen: (String) -> Unit, modifier: Modifier = Modifier, first: Int = 0) {
    val palette = colours
    var shown by remember { mutableIntStateOf(first) }
    Column(modifier) {
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            SymbolSets.forEachIndexed { index, (name, _) ->
                SetTab(name, index == shown) { shown = index }
            }
        }
        val characters = remember(shown) { symbolCharacters(SymbolSets[shown].second) }
        FlowRow(Modifier.fillMaxWidth().heightIn(max = 220.dp).verticalScroll(rememberScrollState()).padding(top = 6.dp)) {
            for (char in characters) {
                Box(
                    Modifier
                        .size(40.dp)
                        .clip(RoundedCornerShape(4.dp))
                        .clickable { chosen(char) }
                        .semantics { contentDescription = char },
                    contentAlignment = Alignment.Center,
                ) {
                    Text(char, color = palette.text, fontSize = 20.sp)
                }
            }
        }
    }
}

@Composable
private fun SetTab(@StringRes name: Int, current: Boolean, onClick: () -> Unit) {
    val palette = colours
    Text(
        stringResource(name),
        Modifier
            .clip(RoundedCornerShape(4.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        color = if (current) palette.accent else palette.textSecondary,
        fontSize = 14.sp,
    )
}
