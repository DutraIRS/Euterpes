package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.heightIn
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.border
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.OutlinedTextField
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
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
 * The Library page, as on the desktop: a search box, the library's folders and pieces as a tree
 * with a way to add one, the details of the chosen piece, and its pages. Tap a piece to choose
 * it, again (or Open this piece) to open it; a long press makes, renames, moves or removes.
 */
@Composable
fun LibraryPage(state: AppState) {
    val root = state.library
    val shut = remember { mutableStateListOf<List<String>>() } // every folder open until shut
    val compact = LocalCompact.current
    Column(Modifier.fillMaxSize().pagePadding()) {
        PageTitle(stringResource(R.string.page_library))
        Spacer(Modifier.height(if (compact) 0.dp else 12.dp))
        // A tablet sets three columns, as the desktop; a phone the details under the tree, or
        // beside it on its side.
        if (LocalLow.current) {
            Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Tree(state, root, shut, Modifier.weight(1f).fillMaxHeight())
                Column(
                    Modifier.weight(0.8f).fillMaxHeight().verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Search(state)
                    if (state.chosenPiece != null) Details(state, Modifier.fillMaxWidth()) else AddButtons(state)
                }
            }
        } else if (compact) {
            Column(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Search(state)
                Tree(state, root, shut, Modifier.weight(1f).fillMaxWidth())
                if (state.chosenPiece != null) Details(state, Modifier.fillMaxWidth()) else AddButtons(state)
            }
        } else {
            Row(Modifier.weight(1f).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Search(state)
                    Tree(state, root, shut, Modifier.weight(1f).fillMaxWidth())
                    AddButtons(state)
                }
                Details(state, Modifier.weight(0.8f).fillMaxHeight())
                val piece = state.chosenPiece
                if (piece == null) {
                    Spacer(Modifier.weight(1.4f))
                } else {
                    PiecePreview(state, piece, Modifier.weight(1.4f).fillMaxHeight())
                }
            }
        }
    }
}

@Composable
private fun Search(state: AppState) {
    val palette = colours
    OutlinedTextField(
        value = state.librarySearch,
        onValueChange = state::searchLibrary,
        placeholder = { Text(stringResource(R.string.library_search), color = palette.textMuted, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) },
        trailingIcon = {
            if (state.librarySearch.isNotEmpty()) {
                ToolButton("clear", stringResource(R.string.clear_search), { state.searchLibrary("") })
            }
        },
        singleLine = true,
        modifier = Modifier.fillMaxWidth(),
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AddButtons(state: AppState) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        PushButton(stringResource(R.string.add_a_piece), state::addFromFile)
        PushButton(stringResource(R.string.new_category), { state.libraryAsk = LibraryAsk.NewCategory("") })
    }
}

/** The library's folders and pieces; while searching, those found, every folder open. */
@Composable
private fun Tree(state: AppState, root: LibraryFolder?, shut: MutableList<List<String>>, modifier: Modifier) {
    val palette = colours
    val found = state.foundPieces
    val shown = found ?: root
    Box(
        modifier
            .clip(RoundedCornerShape(6.dp))
            .background(palette.surface)
            .border(1.dp, palette.border, RoundedCornerShape(6.dp)),
    ) {
        if (shown == null || (shown.folders.isEmpty() && shown.pieces.isEmpty())) {
            val none = if (found != null) R.string.library_nothing_found else R.string.library_empty
            Text(stringResource(none), Modifier.padding(16.dp), color = palette.textMuted)
            return@Box
        }
        val closed = if (found != null) emptyList<List<String>>() else shut
        val rows = flatten(shown, closed, 0).drop(1) // the library itself is not a row
        val list = rememberLazyListState()
        val chosen = state.chosenPiece
        LaunchedEffect(chosen) { // the details under the tree must not hide the piece chosen
            val index = rows.indexOfFirst { it is PieceRow && it.piece.path == chosen?.path }
            if (index >= 0) list.animateScrollToItem((index - 1).coerceAtLeast(0))
        }
        LazyColumn(Modifier.fillMaxSize().padding(vertical = 6.dp), state = list) {
            items(rows) { row ->
                when (row) {
                    is FolderRow -> FolderLine(state, row, row.folder.path !in closed) {
                        if (!shut.remove(row.folder.path)) shut.add(row.folder.path)
                    }
                    is PieceRow -> PieceLine(state, row, state.chosenPiece?.path == row.piece.path) {
                        if (state.chosenPiece?.path == row.piece.path) {
                            state.openPiece(row.piece.path, row.piece.title)
                        } else {
                            state.chosenPiece = row.piece
                        }
                    }
                }
            }
        }
    }
}

private fun flatten(folder: LibraryFolder, shut: List<List<String>>, depth: Int): List<TreeRow> {
    val rows = mutableListOf<TreeRow>(FolderRow(folder, depth - 1))
    if (folder.path !in shut) {
        folder.folders.forEach { rows += flatten(it, shut, depth + 1) }
        folder.pieces.forEach { rows += PieceRow(it, depth) }
    }
    return rows
}

/** How far each level of the tree is indented, and the room for the chevron before a folder. */
private val INDENT = 20.dp
private val CHEVRON = 20.dp

/** One line of the tree: as tall as a finger needs, its contents on one middle line. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun TreeLine(
    depth: Int,
    chosen: Boolean,
    onClick: () -> Unit,
    onHold: () -> Unit,
    content: @Composable RowScope.() -> Unit,
) {
    val palette = colours
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 6.dp)
            .clip(RoundedCornerShape(4.dp))
            .background(if (chosen) palette.accentSubtle else Color.Transparent)
            .combinedClickable(onClick = onClick, onLongClick = onHold)
            .heightIn(min = 44.dp)
            .padding(start = 6.dp + INDENT * depth.coerceAtLeast(0), end = 10.dp, top = 6.dp, bottom = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) { content() }
}

/** A line of the menu a long press opens. */
@Composable
private fun HeldChoice(label: Int, enabled: Boolean = true, onClick: () -> Unit) {
    val palette = colours
    DropdownMenuItem(
        text = { Text(stringResource(label), color = if (enabled) palette.text else palette.textMuted) },
        enabled = enabled,
        onClick = onClick,
    )
}

@Composable
private fun FolderLine(state: AppState, row: FolderRow, expanded: Boolean, onClick: () -> Unit) {
    val palette = colours
    var held by remember { mutableStateOf(false) }
    val path = row.folder.path.joinToString("/")
    fun ask(question: LibraryAsk) {
        held = false
        state.libraryAsk = question
    }
    Box {
        TreeLine(row.depth, false, onClick, { held = true }) {
            Chevron(expanded, palette.textSecondary)
            ToolIcon("library", 18.dp, palette.textSecondary)
            Text(row.folder.name, Modifier.padding(start = 10.dp), color = palette.text, fontSize = 15.sp)
        }
        DropdownMenu(held, onDismissRequest = { held = false }, containerColor = palette.surface) {
            HeldChoice(R.string.new_category) { ask(LibraryAsk.NewCategory(path)) }
            HeldChoice(R.string.rename_category) { ask(LibraryAsk.RenameCategory(path, row.folder.name)) }
            HeldChoice(R.string.move_to) { ask(LibraryAsk.Move(path, row.folder.name)) }
            val empty = row.folder.folders.isEmpty() && row.folder.pieces.isEmpty()
            // While searching, a folder shows only what was found: it may hold more.
            HeldChoice(R.string.remove_category, enabled = empty && state.foundPieces == null) {
                held = false
                state.changeLibrary("remove category", path)
            }
        }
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
 * A piece, with the desktop's page sign. A tablet's tree sets only its title; the composer is
 * the folder it is in, and in its details.
 */
@Composable
private fun PieceLine(state: AppState, row: PieceRow, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    var held by remember { mutableStateOf(false) }
    fun ask(question: LibraryAsk) {
        held = false
        state.libraryAsk = question
    }
    Box {
        TreeLine(row.depth, chosen, onClick, { held = true }) {
            Spacer(Modifier.width(CHEVRON))
            Text("\uD83D\uDCC3", fontSize = 15.sp)
            Text(
                row.piece.title,
                Modifier.padding(start = 8.dp).weight(1f),
                color = palette.text,
                fontSize = 15.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
        DropdownMenu(held, onDismissRequest = { held = false }, containerColor = palette.surface) {
            HeldChoice(R.string.rename_piece) { ask(LibraryAsk.RenamePiece(row.piece)) }
            HeldChoice(R.string.move_to) { ask(LibraryAsk.Move(row.piece.path, row.piece.title)) }
            HeldChoice(R.string.remove_piece) { ask(LibraryAsk.RemovePiece(row.piece)) }
        }
    }
}

/** What is known of the chosen piece, and the button that opens it. */
@Composable
private fun Details(state: AppState, modifier: Modifier) {
    val palette = colours
    val piece = state.chosenPiece
    if (piece != null && LocalCompact.current) {
        Column(modifier) { BriefDetails(state, piece) }
        return
    }
    Column(modifier) {
        if (piece != null) {
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
                Text(piece.title, color = palette.text, fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(10.dp))
                for (line in piece.details) {
                    Text(line, color = palette.text, fontSize = 14.sp)
                    Spacer(Modifier.height(4.dp))
                }
                Spacer(Modifier.height(10.dp))
                PushButton(stringResource(R.string.open_this_piece), { state.openPiece(piece.path, piece.title) })
            }
        } else {
            Spacer(Modifier.weight(1f))
        }
        Text(stringResource(R.string.library_hint), color = palette.textSecondary, fontSize = 13.sp)
    }
}

/** A phone's details: the title and the facts in a few lines, then what to do with the piece. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BriefDetails(state: AppState, piece: LibraryPiece) {
    val palette = colours
    Text(
        piece.title,
        color = palette.text,
        fontSize = 17.sp,
        fontWeight = FontWeight.SemiBold,
        maxLines = 2,
        overflow = TextOverflow.Ellipsis,
    )
    Spacer(Modifier.height(4.dp))
    Text(
        piece.details.joinToString(" · "),
        color = palette.textSecondary,
        fontSize = 13.sp,
        maxLines = 3,
        overflow = TextOverflow.Ellipsis,
    )
    Spacer(Modifier.height(8.dp))
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        PushButton(stringResource(R.string.open_this_piece), { state.openPiece(piece.path, piece.title) }, tone = Tone.ACCENT)
        PushButton(stringResource(R.string.preview), { state.libraryAsk = LibraryAsk.Preview(piece) })
        PushButton(stringResource(R.string.close), { state.chosenPiece = null })
    }
}
