package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.heightIn
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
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
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.ui.text.style.TextOverflow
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
    val compact = LocalCompact.current
    Column(Modifier.fillMaxSize().pagePadding()) {
        PageTitle(stringResource(R.string.page_library))
        Spacer(Modifier.height(6.dp))
        Text(stringResource(R.string.library_hint), color = palette.textSecondary, fontSize = 14.sp)
        Spacer(Modifier.height(if (compact) 10.dp else 14.dp))
        // A tablet sets the details beside the tree, a phone under it once a piece is chosen.
        if (compact) {
            Column(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Tree(state, open, Modifier.weight(1f).fillMaxWidth())
                if (state.chosenPiece != null) Details(state, Modifier.fillMaxWidth())
            }
        } else {
            Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Tree(state, open, Modifier.weight(1f).fillMaxHeight())
                Details(state, Modifier.width(360.dp).fillMaxHeight())
            }
        }
    }
}

/** The library's folders and pieces; a tap on a piece chooses it, a second opens it. */
@Composable
private fun Tree(state: AppState, open: MutableList<List<String>>, modifier: Modifier) {
    val palette = colours
    val root = state.library
    Box(
        modifier
            .clip(RoundedCornerShape(6.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(6.dp)),
    ) {
        if (root == null || (root.folders.isEmpty() && root.pieces.isEmpty())) {
            Text(stringResource(R.string.library_empty), Modifier.padding(16.dp), color = palette.textMuted)
            return@Box
        }
        val rows = flatten(root, open, 0).drop(1) // the library itself is not a row
        val list = rememberLazyListState()
        val chosen = state.chosenPiece
        LaunchedEffect(chosen) { // the details under the tree must not hide the piece chosen
            val index = rows.indexOfFirst { it is PieceRow && it.piece.slug == chosen?.slug }
            if (index >= 0) list.animateScrollToItem((index - 1).coerceAtLeast(0))
        }
        LazyColumn(Modifier.fillMaxSize().padding(vertical = 6.dp), state = list) {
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

private fun flatten(folder: LibraryFolder, open: List<List<String>>, depth: Int): List<TreeRow> {
    val rows = mutableListOf<TreeRow>(FolderRow(folder, depth - 1))
    if (folder.path in open) {
        folder.folders.forEach { rows += flatten(it, open, depth + 1) }
        folder.pieces.forEach { rows += PieceRow(it, depth) }
    }
    return rows
}

/** How far each level of the tree is indented, and the room for the chevron before a folder. */
private val INDENT = 20.dp
private val CHEVRON = 20.dp

/** One line of the tree: as tall as a finger needs, its contents on one middle line. */
@Composable
private fun TreeLine(depth: Int, chosen: Boolean, onClick: () -> Unit, content: @Composable RowScope.() -> Unit) {
    val palette = colours
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 6.dp)
            .clip(RoundedCornerShape(4.dp))
            .background(if (chosen) palette.accentSubtle else Color.Transparent)
            .clickable(onClick = onClick)
            .heightIn(min = 44.dp)
            .padding(start = 6.dp + INDENT * depth.coerceAtLeast(0), end = 10.dp, top = 6.dp, bottom = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) { content() }
}

@Composable
private fun FolderLine(row: FolderRow, expanded: Boolean, onClick: () -> Unit) {
    val palette = colours
    TreeLine(row.depth, false, onClick) {
        Chevron(expanded, palette.textSecondary)
        ToolIcon("library", 18.dp, palette.textSecondary)
        Text(row.folder.name, Modifier.padding(start = 10.dp), color = palette.text, fontSize = 15.sp)
    }
}

/** The tree's chevron: pointing at the folder's name when shut, down when open. */
@Composable
private fun Chevron(open: Boolean, colour: Color) {
    Canvas(Modifier.size(CHEVRON)) {
        val arm = 3.5.dp.toPx()
        val middle = center
        rotate(if (open) 90f else 0f, middle) {
            val stroke = 1.6.dp.toPx()
            drawLine(colour, Offset(middle.x - arm / 2, middle.y - arm), Offset(middle.x + arm / 2, middle.y), stroke, StrokeCap.Round)
            drawLine(colour, Offset(middle.x + arm / 2, middle.y), Offset(middle.x - arm / 2, middle.y + arm), stroke, StrokeCap.Round)
        }
    }
}

/**
 * A piece, its pencil under the names of the folders beside it. A tablet sets the composer at
 * the right; a phone leaves it to the folder the piece is in, so a long title has the room.
 */
@Composable
private fun PieceLine(row: PieceRow, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    val compact = LocalCompact.current
    TreeLine(row.depth, chosen, onClick) {
        Spacer(Modifier.width(CHEVRON))
        ToolIcon("write", 18.dp, if (chosen) palette.accent else palette.textSecondary)
        Text(
            row.piece.title,
            Modifier.padding(start = 10.dp).weight(1f),
            color = palette.text,
            fontSize = 15.sp,
            maxLines = if (compact) 2 else 1,
            overflow = TextOverflow.Ellipsis,
        )
        if (!compact && row.piece.composer.isNotEmpty()) {
            Text(
                row.piece.composer,
                Modifier.padding(start = 12.dp),
                color = palette.textMuted,
                fontSize = 13.sp,
                maxLines = 1,
            )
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
        if (LocalCompact.current) {
            BriefDetails(state, piece)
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

/** A phone's details: the title beside Open, and the facts in a few lines, so the tree keeps room. */
@Composable
private fun BriefDetails(state: AppState, piece: LibraryPiece) {
    val palette = colours
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(
            piece.title,
            Modifier.weight(1f),
            color = palette.text,
            fontSize = 17.sp,
            fontWeight = FontWeight.SemiBold,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        Spacer(Modifier.width(10.dp))
        PushButton(stringResource(R.string.open_score), { state.openPiece(piece.slug) }, tone = Tone.ACCENT)
    }
    Spacer(Modifier.height(6.dp))
    Text(
        piece.details.joinToString(" · "),
        color = palette.textSecondary,
        fontSize = 13.sp,
        maxLines = 3,
        overflow = TextOverflow.Ellipsis,
    )
}
