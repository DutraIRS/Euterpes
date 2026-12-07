package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties

/** A question the Library page asks before it changes the library, or a preview it shows. */
sealed interface LibraryAsk {
    class NewCategory(val inside: String) : LibraryAsk
    class RenameCategory(val path: String, val name: String) : LibraryAsk
    class RenamePiece(val piece: LibraryPiece) : LibraryAsk
    class RemovePiece(val piece: LibraryPiece) : LibraryAsk

    /** Move a category or piece, called [name], into another category. */
    class Move(val path: String, val name: String) : LibraryAsk

    /** A file read, waiting for its details before it joins the library. */
    class Add(val text: String, val title: String, val composer: String) : LibraryAsk

    /** A phone's preview of a piece's pages, over the whole screen. */
    class Preview(val piece: LibraryPiece) : LibraryAsk
}

/** The dialog for what the Library page is asking, if anything. */
@Composable
fun LibraryDialogs(state: AppState) {
    val asked = state.libraryAsk ?: return
    val close = { state.libraryAsk = null }
    when (asked) {
        is LibraryAsk.NewCategory -> NameDialog(R.string.new_category_title, R.string.name, "", close) {
            state.changeLibrary("new category", asked.inside, it)
        }
        is LibraryAsk.RenameCategory -> NameDialog(R.string.rename_category_title, R.string.name, asked.name, close) {
            state.changeLibrary("rename category", asked.path, it)
        }
        is LibraryAsk.RenamePiece -> NameDialog(R.string.rename_piece_title, R.string.field_title, asked.piece.title, close) {
            state.changeLibrary("rename piece", asked.piece.path, it)
        }
        is LibraryAsk.RemovePiece -> RemoveDialog(state, asked.piece, close)
        is LibraryAsk.Move -> MoveDialog(state, asked, close)
        is LibraryAsk.Add -> AddDialog(state, asked, close)
        is LibraryAsk.Preview -> PreviewDialog(state, asked.piece, close)
    }
}

@Composable
private fun Answer(text: Int, enabled: Boolean = true, quiet: Boolean = false, onClick: () -> Unit) {
    val palette = colours
    TextButton(onClick = onClick, enabled = enabled) {
        Text(
            stringResource(text),
            color = when {
                !enabled -> palette.textMuted
                quiet -> palette.textSecondary
                else -> palette.accent
            },
        )
    }
}

@Composable
private fun NameDialog(title: Int, label: Int, now: String, close: () -> Unit, done: (String) -> Unit) {
    val palette = colours
    var written by remember { mutableStateOf(now) }
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(title), color = palette.text) },
        text = {
            OutlinedTextField(
                value = written,
                onValueChange = { written = it },
                label = { Text(stringResource(label)) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
        },
        confirmButton = {
            Answer(R.string.ok, enabled = written.isNotBlank()) {
                close()
                done(written.trim())
            }
        },
        dismissButton = { Answer(R.string.cancel, quiet = true, onClick = close) },
    )
}

@Composable
private fun RemoveDialog(state: AppState, piece: LibraryPiece, close: () -> Unit) {
    val palette = colours
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.remove_piece_title), color = palette.text) },
        text = { Text(stringResource(R.string.remove_piece_sure, piece.title), color = palette.textSecondary) },
        confirmButton = {
            Answer(R.string.remove) {
                close()
                state.changeLibrary("remove piece", piece.path)
            }
        },
        dismissButton = { Answer(R.string.cancel, quiet = true, onClick = close) },
    )
}

@Composable
private fun MoveDialog(state: AppState, asked: LibraryAsk.Move, close: () -> Unit) {
    val palette = colours
    val top = stringResource(R.string.library_top)
    // Not into itself, nor where it already is.
    val folders = remember(state.library) {
        val parent = asked.path.substringBeforeLast('/', "")
        (listOf("" to top) + state.libraryFolders()).filter { (path, _) ->
            path != parent && path != asked.path && !path.startsWith(asked.path + "/")
        }
    }
    var chosen by remember { mutableIntStateOf(0) }
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.move_title, asked.name), color = palette.text) },
        text = {
            Column {
                Text(stringResource(R.string.move_into), color = palette.textSecondary, fontSize = 14.sp)
                Spacer(Modifier.height(8.dp))
                Choice(folders.map { it.second }, chosen, { chosen = it })
            }
        },
        confirmButton = {
            Answer(R.string.move, enabled = folders.isNotEmpty()) {
                close()
                state.changeLibrary("move", asked.path, folders[chosen].first)
            }
        },
        dismissButton = { Answer(R.string.cancel, quiet = true, onClick = close) },
    )
}

/** The fields of a piece's details, as the desktop's "Add to library" asks for them. */
private val Fields = listOf(
    "title" to R.string.field_title,
    "composer" to R.string.field_composer,
    "catalogue" to R.string.field_catalogue,
    "year" to R.string.field_year,
    "character" to R.string.field_character,
    "source" to R.string.field_source,
    "licence" to R.string.field_licence,
    "folder" to R.string.field_folder,
)

@Composable
private fun AddDialog(state: AppState, asked: LibraryAsk.Add, close: () -> Unit) {
    val palette = colours
    val written = remember { mutableStateMapOf("title" to asked.title, "composer" to asked.composer) }
    val ready = !written["title"].isNullOrBlank() && !written["composer"].isNullOrBlank()
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.add_to_library_title), color = palette.text) },
        text = {
            Column(Modifier.heightIn(max = 460.dp).verticalScroll(rememberScrollState())) {
                Text(stringResource(R.string.add_to_library_intro), color = palette.textSecondary, fontSize = 14.sp)
                for ((key, label) in Fields) {
                    OutlinedTextField(
                        value = written[key].orEmpty(),
                        onValueChange = { written[key] = it },
                        label = { Text(stringResource(label)) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                    )
                }
            }
        },
        confirmButton = {
            Answer(R.string.ok, enabled = ready) {
                close()
                state.addPiece(asked.text, written.toMap())
            }
        },
        dismissButton = { Answer(R.string.cancel, quiet = true, onClick = close) },
    )
}

@Composable
private fun PreviewDialog(state: AppState, piece: LibraryPiece, close: () -> Unit) {
    val palette = colours
    Dialog(onDismissRequest = close, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Column(Modifier.fillMaxSize().background(palette.window).padding(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    piece.title,
                    Modifier.weight(1f).padding(start = 8.dp),
                    color = palette.text,
                    fontSize = 16.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Answer(R.string.close, quiet = true, onClick = close)
                PushButton(
                    stringResource(R.string.open_to_practice),
                    {
                        close()
                        state.openPiece(piece.path, toPractice = true)
                    },
                    tone = Tone.ACCENT,
                )
            }
            PiecePreview(state, piece, Modifier.weight(1f).fillMaxWidth().padding(top = 8.dp))
        }
    }
}
