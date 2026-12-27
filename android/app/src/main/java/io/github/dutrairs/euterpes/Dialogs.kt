package io.github.dutrairs.euterpes

import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.roundToInt

/** A keyboard for LaTeX: no capital put first, no word corrected or guessed. */
private val LATEX_KEYS = KeyboardOptions(
    capitalization = KeyboardCapitalization.None,
    autoCorrectEnabled = false,
)

/** The metre a player may write: numbers over a number, such as 3/4 or 3+2/8. */
private val METRE = Regex("""\d+(\+\d+)*/\d+""")

@Composable
fun AnnotationTextDialog(state: AppState) {
    val entry = state.annotationEntry ?: return
    var text by remember(entry) { mutableStateOf(entry.text) }
    val palette = colours
    val latex = entry.kind == "latex"
    val drawing = state.annotationDrawing
    AlertDialog(
        onDismissRequest = state::cancelAnnotationText,
        containerColor = palette.surface,
        title = {
            Text(stringResource(if (latex) R.string.latex_annotation else R.string.annotation_text), color = palette.text)
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    text,
                    {
                        text = it
                        state.forgetAnnotationProblem()
                    },
                    Modifier.fillMaxWidth(),
                    enabled = !drawing,
                    minLines = 3,
                    // LaTeX is typed as written: no capitals or corrections put in for the writer.
                    keyboardOptions = if (latex) LATEX_KEYS else KeyboardOptions.Default,
                    textStyle = if (latex) LocalTextStyle.current.copy(fontFamily = FontFamily.Monospace) else LocalTextStyle.current,
                )
                if (drawing) LinearProgressIndicator(Modifier.fillMaxWidth(), color = palette.accent)
                if (state.annotationProblem.isNotEmpty()) {
                    Text(state.annotationProblem, color = palette.danger, fontSize = 14.sp)
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { state.finishAnnotationText(text) }, enabled = text.isNotBlank() && !drawing) {
                Text(stringResource(R.string.ok), color = palette.accent)
            }
        },
        dismissButton = {
            TextButton(onClick = state::cancelAnnotationText, enabled = !drawing) {
                Text(stringResource(R.string.cancel), color = palette.textSecondary)
            }
        },
    )
}

/**
 * A problem in the text, as the desktop's window tells it: which of how many and on what line,
 * what is wrong, and the line as written. The text panel behind has it selected.
 */
@Composable
fun ProblemDialog(state: AppState) {
    val number = state.problemShown ?: return
    val found = state.textProblems
    val problem = found.getOrNull(number) ?: return
    val palette = colours
    AlertDialog(
        onDismissRequest = state::closeProblem,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.problem_title), color = palette.text, fontSize = 18.sp) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text(
                    stringResource(R.string.problem_where, number + 1, found.size, problem.line),
                    color = palette.textSecondary,
                    fontSize = 14.sp,
                )
                Text(problem.message, Modifier.padding(vertical = 8.dp), color = palette.text, fontSize = 15.sp)
                Text(problem.written, color = palette.text, fontSize = 14.sp, fontFamily = FontFamily.Monospace)
            }
        },
        confirmButton = {
            TextButton(onClick = state::nextProblem) {
                Text(stringResource(R.string.problem_next), color = palette.accent)
            }
        },
        dismissButton = {
            TextButton(onClick = state::closeProblem) {
                Text(stringResource(R.string.close), color = palette.textSecondary)
            }
        },
    )
}

@Composable
fun AnnotationPenDialog(state: AppState, close: () -> Unit) {
    val palette = colours
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.annotation_pen), color = palette.text) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                Text(stringResource(R.string.annotation_colour), color = palette.text)
                Swatching(android.graphics.Color.parseColor(state.penColour)) {
                    state.penColour = String.format(java.util.Locale.ROOT, "#%06X", it and 0xffffff)
                }
                val width = stringResource(R.string.annotation_width, state.penWidth)
                Text(width, color = palette.text)
                Slider(state.penWidth, { state.penWidth = it }, Modifier.spoken(width), valueRange = 0.1f..4f, steps = 38)
                val opacity = stringResource(R.string.annotation_opacity, (state.penOpacity * 100).toInt())
                Text(opacity, color = palette.text)
                Slider(state.penOpacity, { state.penOpacity = it }, Modifier.spoken(opacity), valueRange = 0.1f..1f, steps = 8)
            }
        },
        confirmButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
    )
}

/**
 * What a command asks for before it can be done, as the desktop's palette asks: words above the
 * note, a tempo (a word, a number or both), another metre, or another key from the full list.
 */
@Composable
fun AskDialog(state: AppState) {
    ConfirmDialog(state)
    IncludedDialog(state)
    val asked = state.asking ?: return
    val close = { state.asking = null }
    if (asked == "key other") {
        KeyDialog(state, close)
        return
    }
    if (asked == AppState.SAVE_AS) {
        SaveDialog(state, close)
        return
    }
    if (asked == "tempo") {
        TempoDialog(state, close)
        return
    }
    if (asked == "emoji") {
        EmojiDialog(state, close)
        return
    }
    val text = asked == "text"
    val (title, prompt) = if (text) R.string.text_title to R.string.text_prompt else R.string.metre_title to R.string.metre_prompt
    var written by remember { mutableStateOf(TextFieldValue("")) }
    var symbols by remember { mutableStateOf(false) }
    val palette = colours
    val wrong = stringResource(R.string.metre_wrong)
    val symbolsName = stringResource(R.string.symbols_and_emoji)
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(title), color = palette.text) },
        text = {
            Column {
                Text(stringResource(prompt), color = palette.textSecondary, fontSize = 14.sp)
                OutlinedTextField(
                    value = written,
                    onValueChange = { written = it },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                    trailingIcon = if (!text) null else {
                        {
                            // The desktop's ☺ beside the box: the grid of symbols and emoji.
                            Text(
                                "☺",
                                Modifier
                                    .clickable { symbols = !symbols }
                                    .semantics { contentDescription = symbolsName }
                                    .padding(8.dp),
                                color = if (symbols) palette.accent else palette.textSecondary,
                                fontSize = 22.sp,
                            )
                        }
                    },
                )
                if (symbols) {
                    SymbolGrid({ written = inserted(written, it) }, Modifier.padding(top = 8.dp))
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                close()
                val command = commandFor(asked, written.text)
                if (command == null) state.flash(wrong) else state.command(command)
            }) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/**
 * The command for what was written: `text dolce`, or `text ` for nothing, which clears the
 * words above the note, as the box's prompt and the desktop say; `time 3/4`; null for a metre
 * that is not one.
 */
fun commandFor(asked: String, written: String): String? {
    val words = written.trim()
    return when (asked) {
        "text" -> "text $words"
        else -> words.replace(" ", "").takeIf { METRE.matches(it) }?.let { "time $it" }
    }
}

/** [char] written into [value] where its cursor is, over what is selected, the cursor after it. */
fun inserted(value: TextFieldValue, char: String): TextFieldValue {
    val start = minOf(value.selection.start, value.selection.end)
    val end = maxOf(value.selection.start, value.selection.end)
    val text = value.text.substring(0, start) + char + value.text.substring(end)
    return TextFieldValue(text, TextRange(start + char.length))
}

/**
 * The desktop's Tempo window: a tempo word, chosen or written, and the crotchets a minute, each
 * optional. Choosing a word offers its usual speed.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TempoDialog(state: AppState, close: () -> Unit) {
    val palette = colours
    var word by remember { mutableStateOf("") }
    var withNumber by remember { mutableStateOf(true) }
    var number by remember { mutableIntStateOf(100) }
    val choose: (String) -> Unit = { chosen ->
        word = chosen
        TEMPO_SPEEDS[chosen]?.let { number = it }
    }
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.tempo_title), color = palette.text) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                OutlinedTextField(
                    value = word,
                    onValueChange = choose,
                    singleLine = true,
                    label = { Text(stringResource(R.string.tempo_word)) },
                    placeholder = { Text(stringResource(R.string.tempo_word_hint)) },
                    modifier = Modifier.fillMaxWidth(),
                )
                FlowRow(
                    Modifier.fillMaxWidth().padding(top = 8.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    for (offered in TEMPO_WORDS) {
                        PushButton(offered, { choose(offered) }, checked = word.trim() == offered)
                    }
                }
                Row(Modifier.padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                    CheckRow(stringResource(R.string.tempo_per_minute), withNumber, { withNumber = it })
                    Stepper(
                        number.toString(),
                        { number = (number - 1).coerceIn(TEMPO_NUMBERS) },
                        { number = (number + 1).coerceIn(TEMPO_NUMBERS) },
                        stringResource(R.string.slower),
                        stringResource(R.string.faster),
                        enabled = withNumber,
                    )
                }
                Slider(
                    number.toFloat(),
                    { number = it.roundToInt() },
                    Modifier.spoken(stringResource(R.string.tempo_per_minute)),
                    valueRange = TEMPO_NUMBERS.first.toFloat()..TEMPO_NUMBERS.last.toFloat(),
                    enabled = withNumber,
                )
            }
        },
        confirmButton = {
            TextButton(onClick = {
                close()
                state.command(tempoCommand(word, number.takeIf { withNumber }))
            }) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/** The palette's ☺, as the desktop's: the grid open at the emoji, a tap writing one above the note. */
@Composable
private fun EmojiDialog(state: AppState, close: () -> Unit) {
    val palette = colours
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.symbols_and_emoji), color = palette.text) },
        text = {
            SymbolGrid({
                close()
                state.command("text $it")
            }, first = EMOJI_SET)
        },
        confirmButton = {},
        dismissButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

@Composable
private fun KeyDialog(state: AppState, close: () -> Unit) {
    val palette = colours
    val keys = state.palette?.keys.orEmpty()
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.key_title), color = palette.text) },
        text = {
            Column {
                Text(stringResource(R.string.key_prompt), color = palette.textSecondary, fontSize = 14.sp)
                LazyColumn(Modifier.heightIn(max = 360.dp).padding(top = 8.dp)) {
                    items(keys) { (name, command) ->
                        Text(
                            name,
                            Modifier
                                .fillMaxWidth()
                                .clickable {
                                    close()
                                    state.command(command)
                                }
                                .padding(vertical = 10.dp, horizontal = 4.dp),
                            color = palette.text,
                            fontSize = 15.sp,
                        )
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/**
 * Save's question for a new score: the title it is kept under, and the folder of the library
 * it joins (as the desktop's "add to library" asks), the library's top unless one is chosen.
 */
@Composable
private fun SaveDialog(state: AppState, close: () -> Unit) {
    val palette = colours
    var written by remember { mutableStateOf(state.title) }
    val folders = remember(state.library) { state.libraryFolders() }
    var folder by remember { mutableIntStateOf(0) }
    val top = stringResource(R.string.library_top)
    val cancel = {
        close()
        state.cancelSaveAs()
    }
    AlertDialog(
        onDismissRequest = cancel,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.save_title), color = palette.text) },
        text = {
            Column {
                Text(stringResource(R.string.save_prompt), color = palette.textSecondary, fontSize = 14.sp)
                OutlinedTextField(
                    value = written,
                    onValueChange = { written = it },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                )
                Text(
                    stringResource(R.string.save_folder),
                    color = palette.textSecondary,
                    fontSize = 14.sp,
                    modifier = Modifier.padding(top = 14.dp, bottom = 6.dp),
                )
                Choice(listOf(top) + folders.map { it.second }, folder, { folder = it })
            }
        },
        confirmButton = {
            TextButton(
                onClick = {
                    close()
                    state.saveAs(written, folders.getOrNull(folder - 1)?.first.orEmpty())
                },
                enabled = written.isNotBlank(),
            ) { Text(stringResource(R.string.save_score), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = cancel) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/** Asked when a score opened from storage includes files Android has not let the app read. */
@Composable
private fun IncludedDialog(state: AppState) {
    val asked = state.missingIncludes ?: return
    val palette = colours
    val words = if (asked.again) R.string.includes_again else R.string.includes_ask
    AlertDialog(
        onDismissRequest = { state.answerMissing(null) },
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.includes_title), color = palette.text) },
        text = { Text(stringResource(words, asked.names), color = palette.textSecondary) },
        confirmButton = {
            TextButton(onClick = { state.answerMissing(true) }) {
                Text(stringResource(R.string.includes_folder), color = palette.accent)
            }
        },
        dismissButton = {
            Row {
                TextButton(onClick = { state.answerMissing(null) }) {
                    Text(stringResource(R.string.cancel), color = palette.textSecondary)
                }
                TextButton(onClick = { state.answerMissing(false) }) {
                    Text(stringResource(R.string.includes_files), color = palette.accent)
                }
            }
        },
    )
}

/** The desktop's question before the score is replaced: save the changes, drop them, or stay. */
@Composable
private fun ConfirmDialog(state: AppState) {
    LossDialog(state)
    if (state.confirming == null) return
    val palette = colours
    val name = state.title.ifEmpty { stringResource(R.string.untitled) }
    AlertDialog(
        onDismissRequest = { state.answerConfirm(null) },
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.confirm_title, name), color = palette.text) },
        confirmButton = {
            TextButton(onClick = { state.answerConfirm(true) }) {
                Text(stringResource(R.string.save_score), color = palette.accent)
            }
        },
        dismissButton = {
            Row {
                TextButton(onClick = { state.answerConfirm(null) }) {
                    Text(stringResource(R.string.cancel), color = palette.textSecondary)
                }
                TextButton(onClick = { state.answerConfirm(false) }) {
                    Text(stringResource(R.string.discard), color = palette.textSecondary)
                }
            }
        },
    )
}

/** What a format cannot hold of the score, said before it is written, as the desktop says it. */
@Composable
private fun LossDialog(state: AppState) {
    val asked = state.losing ?: return
    val palette = colours
    var quiet by remember(asked) { mutableStateOf(false) }
    val note = when {
        !state.options.exportCopy || asked.kind == ExportKind.PDF || asked.kind == ExportKind.LILYPOND -> R.string.loses_for_good
        asked.hasAnnotations -> R.string.loses_but_kept_annotations
        else -> R.string.loses_but_kept
    }
    AlertDialog(
        onDismissRequest = { state.answerLosses(false) },
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.loses_title, asked.kind.name), color = palette.text, fontSize = 18.sp) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                for (each in asked.lost) Text("• $each", color = palette.text, fontSize = 14.sp)
                Text(stringResource(note), Modifier.padding(vertical = 8.dp), color = palette.textSecondary, fontSize = 14.sp)
                CheckRow(stringResource(R.string.not_again), quiet, { quiet = it })
            }
        },
        confirmButton = {
            TextButton(onClick = { state.answerLosses(true, quiet) }) {
                Text(stringResource(R.string.export), color = palette.accent)
            }
        },
        dismissButton = {
            TextButton(onClick = { state.answerLosses(false) }) {
                Text(stringResource(R.string.cancel), color = palette.accent)
            }
        },
    )
}
