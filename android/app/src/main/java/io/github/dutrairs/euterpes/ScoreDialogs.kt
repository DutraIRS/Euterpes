package io.github.dutrairs.euterpes

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The score's windows, as the desktop's: Instruments, Titles and Transpose. */
@Composable
fun ScoreDialogs(state: AppState) {
    InstrumentsDialog(state)
    TitlesDialog(state)
    TransposeDialog(state)
}

/**
 * The Instruments window, as the desktop's: add a staff for an instrument; choose a staff of the
 * score to move, name, take out or extract, and say who plays it, which checks its range. A note
 * found out of range is chosen on the score and brought into view. Every change is an edit of
 * the text, which Undo takes back.
 */
@Composable
@OptIn(ExperimentalLayoutApi::class)
private fun InstrumentsDialog(state: AppState) {
    if (!state.instrumentsOpen) return
    val palette = colours
    val choices = state.instruments
    val close = { state.instrumentsOpen = false }
    var adding by remember { mutableIntStateOf(0) }
    var picked by remember { mutableIntStateOf(0) }
    var renaming by remember { mutableStateOf<StaffInfo?>(null) }
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.group_instruments), color = palette.text) },
        text = {
            if (choices == null) {
                CircularProgressIndicator(color = palette.accent)
                return@AlertDialog
            }
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Caption(stringResource(R.string.add_an_instrument))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Choice(choices.shown, adding.coerceIn(0, choices.shown.lastIndex), { adding = it })
                    PushButton(stringResource(R.string.add_staff), { state.addInstrument(choices.names[adding]) })
                }
                Caption(stringResource(R.string.a_staff_of_score))
                val staves = choices.staves
                if (staves.isEmpty()) {
                    Text(stringResource(R.string.no_staff), color = palette.textSecondary, fontSize = 14.sp)
                    return@Column
                }
                val index = picked.coerceIn(0, staves.lastIndex)
                val staff = staves[index]
                LaunchedEffect(staff.number, choices) { state.checkRange(staff.number) }
                Choice(staves.map { it.label }, index, { picked = it })
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    PushButton(stringResource(R.string.staff_move_up), {
                        state.moveStaff(staff.number, -1)
                        picked = index - 1 // the staff moved stays the one chosen, as on the desktop
                    }, enabled = index > 0)
                    PushButton(stringResource(R.string.staff_move_down), {
                        state.moveStaff(staff.number, 1)
                        picked = index + 1
                    }, enabled = index < staves.lastIndex)
                    PushButton(stringResource(R.string.staff_rename), { renaming = staff })
                    PushButton(stringResource(R.string.staff_remove), { state.removeStaff(staff.number) }, enabled = staves.size > 1)
                    PushButton(stringResource(R.string.extract_this_part), { state.extractPart(staff.number) })
                }
                // Who plays it: the range is checked against the one chosen, then it may be given.
                val check = state.rangeCheck?.takeIf { it.staff == staff.number }
                val played = choices.names.indexOf(check?.instrument.orEmpty()) + 1 // 0: none
                Caption(stringResource(R.string.played_by))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Choice(listOf("—") + choices.shown, played, { chosen ->
                        state.checkRange(staff.number, choices.names.getOrElse(chosen - 1) { "" })
                    })
                    PushButton(
                        stringResource(R.string.use_for_staff),
                        { state.changeInstrument(staff.number, choices.names[played - 1]) },
                        enabled = played > 0 && choices.names[played - 1] != staff.instrument,
                    )
                }
                if (check != null && check.message.isNotEmpty()) {
                    Text(check.message, color = palette.textSecondary, fontSize = 14.sp)
                    for ((event, words) in check.notes) {
                        Text(
                            words,
                            Modifier
                                .fillMaxWidth()
                                .clickable {
                                    close()
                                    state.showEvent(event)
                                }
                                .padding(vertical = 8.dp, horizontal = 4.dp),
                            color = palette.accent,
                            fontSize = 14.sp,
                        )
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.close), color = palette.accent) }
        },
    )
    renaming?.let { staff ->
        NameStaffDialog(staff, { renaming = null }) { name -> state.renameStaff(staff.number, name) }
    }
}

/** Ask for a staff's name, as written over its first line. */
@Composable
private fun NameStaffDialog(staff: StaffInfo, close: () -> Unit, name: (String) -> Unit) {
    val palette = colours
    var written by remember(staff.number) { mutableStateOf(staff.label) }
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.name_staff), color = palette.text) },
        text = {
            Column {
                Text(stringResource(R.string.name_staff_prompt), color = palette.textSecondary, fontSize = 14.sp)
                OutlinedTextField(written, { written = it }, Modifier.fillMaxWidth().padding(top = 8.dp), singleLine = true)
            }
        },
        confirmButton = {
            TextButton(onClick = {
                close()
                name(written.trim())
            }, enabled = written.isNotBlank()) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/** The Titles window, as the desktop's: dedication, title, subtitle, composer and opus, as one Undo step. */
@Composable
private fun TitlesDialog(state: AppState) {
    val fields = state.titleFields ?: return
    val palette = colours
    val values = remember(fields) { mutableStateMapOf<String, String>().apply { fields.forEach { put(it.name, it.value) } } }
    AlertDialog(
        onDismissRequest = state::closeTitles,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.titles), color = palette.text) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                for (field in fields) {
                    OutlinedTextField(
                        values[field.name].orEmpty(),
                        { values[field.name] = it },
                        Modifier.fillMaxWidth(),
                        label = { Text(field.label) },
                        placeholder = { Text(stringResource(R.string.title_none)) },
                        singleLine = true,
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { state.setTitles(values.toMap()) }) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = state::closeTitles) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

/**
 * The Transpose window, as the desktop's: by an interval up or down, or to a key of the music's
 * mode the nearest way; the notes chosen, or the whole score.
 */
@Composable
private fun TransposeDialog(state: AppState) {
    val offered = state.transposeChoices ?: return
    val palette = colours
    var toKey by remember { mutableStateOf(false) }
    var up by remember { mutableStateOf(true) }
    var interval by remember { mutableIntStateOf(1) } // a major second, as the desktop starts
    var key by remember { mutableIntStateOf(offered.key) }
    val some = state.chosen.isNotEmpty()
    var whole by remember { mutableStateOf(!some) }
    AlertDialog(
        onDismissRequest = state::closeTranspose,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.transpose), color = palette.text) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Radio(stringResource(R.string.transpose_by_interval), !toKey) { toKey = false }
                Labelled(stringResource(R.string.transpose_direction)) {
                    Choice(
                        listOf(stringResource(R.string.transpose_up), stringResource(R.string.transpose_down)),
                        if (up) 0 else 1,
                        {
                            up = it == 0
                            toKey = false
                        },
                    )
                }
                Labelled(stringResource(R.string.transpose_interval)) {
                    Choice(offered.intervals.map { it.first }, interval, {
                        interval = it
                        toKey = false
                    })
                }
                Radio(stringResource(R.string.transpose_to_key), toKey) { toKey = true }
                Labelled(stringResource(R.string.key_title)) {
                    Choice(offered.keys.map { it.first }, key, {
                        key = it
                        toKey = true
                    })
                }
                Radio(stringResource(R.string.transpose_selected), !whole, enabled = some) { whole = false }
                Radio(stringResource(R.string.transpose_whole), whole) { whole = true }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                val (_, steps, semitones) = offered.intervals[interval]
                val sign = if (up) 1 else -1
                state.transpose(sign * steps, sign * semitones, if (toKey) offered.keys[key].second else null, whole)
            }) { Text(stringResource(R.string.ok), color = palette.accent) }
        },
        dismissButton = {
            TextButton(onClick = state::closeTranspose) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}

@Composable
private fun Caption(text: String) {
    Text(text, color = colours.text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
}

/** A label before its control, indented under the choice it belongs to. */
@Composable
private fun Labelled(label: String, content: @Composable () -> Unit) {
    Row(Modifier.padding(start = 40.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(label, color = colours.textSecondary, fontSize = 14.sp)
        content()
    }
}

/** A radio button with its words, in the accent colour when chosen. */
@Composable
private fun Radio(text: String, chosen: Boolean, enabled: Boolean = true, choose: () -> Unit) {
    val palette = colours
    Row(
        Modifier.fillMaxWidth().clickable(enabled = enabled, onClick = choose),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(
            chosen, choose, enabled = enabled,
            colors = RadioButtonDefaults.colors(selectedColor = palette.accent, unselectedColor = palette.borderStrong),
        )
        Text(text, color = if (enabled) palette.text else palette.textMuted, fontSize = 14.sp)
    }
}
