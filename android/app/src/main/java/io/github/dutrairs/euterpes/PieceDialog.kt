package io.github.dutrairs.euterpes

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * A file that holds several pieces, as a LaTeX document may: which one to take, as the desktop
 * asks. Each is named by its number, with its title when it has one of its own.
 */
@Composable
fun PieceDialog(state: AppState) {
    val asked = state.piecesAsk ?: return
    val palette = colours
    val close = { state.piecesAsk = null }
    val count = asked.pieces.size
    AlertDialog(
        onDismissRequest = close,
        containerColor = palette.surface,
        title = { Text(stringResource(R.string.app_name), color = palette.text) },
        text = {
            Column {
                Text(pluralStringResource(R.plurals.pieces_which, count, count), color = palette.textSecondary, fontSize = 14.sp)
                LazyColumn(Modifier.heightIn(max = 360.dp).padding(top = 8.dp)) {
                    items(count) { index ->
                        val piece = asked.pieces[index]
                        Column(
                            Modifier
                                .fillMaxWidth()
                                .clickable {
                                    close()
                                    asked.take(piece)
                                }
                                .padding(vertical = 10.dp, horizontal = 4.dp),
                        ) {
                            Text(stringResource(R.string.piece_number, index + 1), color = palette.text, fontSize = 15.sp)
                            val title = piece.title
                            if (title.isNotEmpty() && title != asked.name) {
                                Text(title, color = palette.textSecondary, fontSize = 13.sp)
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {},
        dismissButton = {
            TextButton(onClick = close) { Text(stringResource(R.string.cancel), color = palette.textSecondary) }
        },
    )
}
