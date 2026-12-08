package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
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
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.isShiftPressed
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import androidx.compose.ui.layout.layout
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.max
import kotlin.math.roundToInt

/** How far down the score the box is brought, so the keyboard never covers it. */
private const val IN_SIGHT = 0.25f

/**
 * The box lyrics and chord names are typed into, under the note, as the desktop's
 * (euterpes/ui/lyric_entry.py). Space goes to the next note and a hyphen joins the syllable to
 * the next one; the keyboard's Done, or ✓, writes and closes; ‹ and › are Shift+Tab and Tab,
 * and ✕ is Esc.
 */
@Composable
fun WordBox(state: AppState, view: ScoreViewState, sheets: Sheets) {
    val entry = state.entry ?: return
    LaunchedEffect(sheets, entry) { state.loadEntryPlace() }
    val (page, at) = state.entryPlace ?: return
    if (page !in sheets.pages.indices) return
    // Brought into sight once for each note.
    LaunchedEffect(page, at) {
        val top = view.sheetTop(sheets, page) + at.y * view.zoom
        view.scrollY += top - view.height * IN_SIGHT
        view.scrollX += view.sheetLeft(sheets, page) + at.x * view.zoom - view.width / 2f
        view.clamp(sheets)
    }
    val palette = colours
    var field by remember(entry) {
        mutableStateOf(TextFieldValue(entry.text, TextRange(0, entry.text.length)))
    }
    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { focus.requestFocus() }
    val lyrics = entry.kind == LYRICS
    val name = stringResource(if (lyrics) R.string.lyrics_box else R.string.chord_box)
    fun write(step: Int, hyphen: Boolean = false, text: String = field.text) =
        state.typeWord(text, hyphen, step)
    Column(
        // Centred on the note, and kept inside the score's edges.
        Modifier.layout { measurable, constraints ->
            val placed = measurable.measure(constraints.copy(minWidth = 0, minHeight = 0))
            layout(constraints.maxWidth, constraints.maxHeight) {
                val x = view.sheetLeft(sheets, page) + at.x * view.zoom - placed.width / 2f
                val y = view.sheetTop(sheets, page) + at.y * view.zoom
                placed.place(
                    IntOffset(
                        x.roundToInt().coerceIn(0, max(constraints.maxWidth - placed.width, 0)),
                        y.roundToInt(),
                    ),
                )
            }
        },
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        BasicTextField(
            value = field,
            onValueChange = {
                val text = it.text
                when {
                    lyrics && text.endsWith(" ") -> write(1, text = text.dropLast(1))
                    lyrics && text.endsWith("-") -> write(1, hyphen = true, text = text.dropLast(1))
                    else -> field = it
                }
            },
            modifier = Modifier
                .width(120.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(palette.surface)
                .border(1.5.dp, palette.accent, RoundedCornerShape(4.dp))
                .padding(horizontal = 6.dp, vertical = 8.dp)
                .focusRequester(focus)
                .semantics { contentDescription = name }
                // A keyboard attached has the desktop's own keys.
                .onPreviewKeyEvent {
                    if (it.type != KeyEventType.KeyDown) return@onPreviewKeyEvent false
                    when (it.key) {
                        Key.Tab -> write(if (it.isShiftPressed) -1 else 1)
                        Key.Enter, Key.NumPadEnter -> write(0)
                        Key.Escape -> state.stopTool()
                        else -> return@onPreviewKeyEvent false
                    }
                    true
                },
            singleLine = true,
            textStyle = TextStyle(color = palette.text, fontSize = 16.sp, textAlign = TextAlign.Center),
            cursorBrush = SolidColor(palette.accent),
            keyboardOptions = KeyboardOptions(
                // A chord begins with a capital, and only begins: Am7, not AM7.
                capitalization = if (lyrics) KeyboardCapitalization.None else KeyboardCapitalization.Sentences,
                autoCorrectEnabled = false,
                imeAction = ImeAction.Done,
            ),
            keyboardActions = KeyboardActions(onDone = { write(0) }),
        )
        Row(
            Modifier
                .padding(top = 4.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(palette.surface)
                .border(1.dp, palette.border, RoundedCornerShape(4.dp)),
        ) {
            ToolButton("back", stringResource(R.string.word_before), { write(-1) })
            ToolButton("forward", stringResource(R.string.word_next), { write(1) })
            // The desktop has Enter for this, and no icon of its own.
            ToolButton("", stringResource(R.string.word_done), { write(0) }, drawn = {
                Text("✓", color = it, fontSize = 18.sp)
            })
            ToolButton("clear", stringResource(R.string.word_cancel), { state.stopTool() })
        }
    }
}
