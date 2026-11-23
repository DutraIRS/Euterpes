package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** One row of the tree as it is shown: a folder or a piece, at a depth. */
private sealed interface TreeRow {
    val depth: Int
}

private class FolderRow(val folder: LibraryFolder, override val depth: Int) : TreeRow
private class PieceRow(val piece: LibraryPiece, override val depth: Int) : TreeRow

/**
 * The Library page, as on the desktop: the library's folders (categories, authors) and pieces
 * as a tree, and what is known of the chosen piece beside it. Tap a piece to choose it; tap it
 * again, or Open, to open it on the Write page.
 */
@Composable
fun LibraryPage(state: AppState) {
    val palette = colours
    val root = state.library
    val open = remember { mutableStateListOf<List<String>>() }
    if (root != null && open.isEmpty()) {
        fun openAll(folder: LibraryFolder) { // every folder open, so the pieces show at once
            open.add(folder.path)
            folder.folders.forEach(::openAll)
        }
        openAll(root)
    }
    Column(Modifier.fillMaxSize().padding(horizontal = 30.dp, vertical = 22.dp)) {
        PageTitle(stringResource(R.string.page_library))
        Spacer(Modifier.height(6.dp))
        Text(stringResource(R.string.library_hint), color = palette.textSecondary, fontSize = 14.sp)
        Spacer(Modifier.height(14.dp))
        Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            Box(
                Modifier
                    .weight(1f)
                    .fillMaxHeight()
                    .clip(RoundedCornerShape(6.dp))
                    .background(palette.surface)
                    .border(1.dp, palette.border, RoundedCornerShape(6.dp)),
            ) {
                if (root == null || (root.folders.isEmpty() && root.pieces.isEmpty())) {
                    Text(stringResource(R.string.library_empty), Modifier.padding(16.dp), color = palette.textMuted)
                } else {
                    val rows = flatten(root, open, 0).drop(1) // the library itself is not a row
                    LazyColumn(Modifier.fillMaxSize().padding(vertical = 6.dp)) {
                        items(rows) { row ->
                            when (row) {
                                is FolderRow -> FolderLine(row, row.folder.path in open) {
                                    if (!open.remove(row.folder.path)) open.add(row.folder.path)
                                }
                                is PieceRow -> PieceLine(row, state.chosenPiece?.slug == row.piece.slug) {
                                    if (state.chosenPiece?.slug == row.piece.slug) {
                                        state.openPiece(row.piece.slug)
                                    } else {
                                        state.chosenPiece = row.piece
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Details(state, Modifier.width(360.dp).fillMaxHeight())
        }
    }
}

private fun flatten(folder: LibraryFolder, open: List<List<String>>, depth: Int): List<TreeRow> {
    val rows = mutableListOf<TreeRow>(FolderRow(folder, depth - 1))
    if (folder.path in open) {
        folder.folders.forEach { rows += flatten(it, open, depth + 1) }
        folder.pieces.forEach { rows += PieceRow(it, depth) }
    }
    return rows
}

@Composable
private fun FolderLine(row: FolderRow, expanded: Boolean, onClick: () -> Unit) {
    val palette = colours
    Row(
        Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(start = (12 + row.depth * 22).dp, end = 12.dp, top = 9.dp, bottom = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(if (expanded) "▾" else "▸", Modifier.width(18.dp), color = palette.textSecondary, fontSize = 14.sp)
        ToolIcon("library", 18.dp, palette.textSecondary)
        Text(row.folder.name, Modifier.padding(start = 8.dp), color = palette.text, fontSize = 15.sp)
    }
}

@Composable
private fun PieceLine(row: PieceRow, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 6.dp)
            .clip(RoundedCornerShape(4.dp))
            .background(if (chosen) palette.accentSubtle else Color.Transparent)
            .clickable(onClick = onClick)
            .padding(start = (6 + 18 + row.depth * 22).dp, end = 12.dp, top = 9.dp, bottom = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        ToolIcon("write", 18.dp, if (chosen) palette.accent else palette.textSecondary)
        Text(row.piece.title, Modifier.padding(start = 8.dp).weight(1f), color = palette.text, fontSize = 15.sp)
        if (row.piece.composer.isNotEmpty()) {
            Text(row.piece.composer, color = palette.textMuted, fontSize = 13.sp)
        }
    }
}

/** What is known of the chosen piece, and the button that opens it. */
@Composable
private fun Details(state: AppState, modifier: Modifier) {
    val palette = colours
    val piece = state.chosenPiece
    Column(
        modifier
            .clip(RoundedCornerShape(6.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(6.dp))
            .padding(18.dp),
    ) {
        if (piece == null) {
            Text(stringResource(R.string.library_hint), color = palette.textMuted, fontSize = 14.sp)
            return@Column
        }
        Text(piece.title, color = palette.text, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(10.dp))
        for (line in piece.details) {
            Text(line, color = palette.textSecondary, fontSize = 14.sp)
            Spacer(Modifier.height(4.dp))
        }
        Spacer(Modifier.weight(1f))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PushButton(stringResource(R.string.open_score), { state.openPiece(piece.slug) }, tone = Tone.ACCENT)
        }
    }
}
