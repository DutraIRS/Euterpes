package io.github.dutrairs.euterpes

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** The Write page, as on the desktop: the ribbon, the LilyPond text at the left, the score. */
@Composable
fun WritePage(state: AppState) {
    Column(Modifier.fillMaxSize()) {
        Ribbon(state)
        Row(Modifier.weight(1f).fillMaxWidth()) {
            if (state.showText) {
                TextPanel(state.scoreText, Modifier.fillMaxHeight().width(380.dp))
            }
            SlideTab(state)
            ScoreView(state, Modifier.weight(1f).fillMaxHeight())
        }
    }
}

private val Tabs = listOf(R.string.tab_write, R.string.tab_marks, R.string.tab_score, R.string.tab_view)

/** The ribbon: its tabs, the file buttons at the right, and the chosen tab's groups. */
@Composable
private fun Ribbon(state: AppState) {
    val palette = colours
    val border = palette.border
    Column(
        Modifier
            .fillMaxWidth()
            .background(palette.window)
            .drawBehind {
                drawLine(border, Offset(0f, size.height), Offset(size.width, size.height), 1.dp.toPx())
            },
    ) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Tabs.forEachIndexed { index, label -> RibbonTab(stringResource(label), state.ribbonTab == index) { state.ribbonTab = index } }
            Box(Modifier.weight(1f))
            val later = stringResource(R.string.not_yet)
            ToolButton("new", stringResource(R.string.new_score), { state.flash(later) }, enabled = false)
            ToolButton("open", stringResource(R.string.open_score), { state.page = Page.LIBRARY })
            ToolButton("save", stringResource(R.string.save_score), {}, enabled = false)
            Divider(Modifier.padding(horizontal = 4.dp).height(24.dp))
            ToolButton("import", stringResource(R.string.import_score), {}, label = stringResource(R.string.import_score), enabled = false)
            ToolButton("record", stringResource(R.string.record), {}, label = stringResource(R.string.record), enabled = false)
            ToolButton("export", stringResource(R.string.export), {}, label = stringResource(R.string.export), enabled = false)
        }
        Row(
            Modifier
                .fillMaxWidth()
                .height(104.dp)
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 8.dp, vertical = 4.dp),
            verticalAlignment = Alignment.Top,
        ) {
            when (state.ribbonTab) {
                0 -> WriteTab(state)
                3 -> ViewTab(state)
                else -> EditingLater()
            }
        }
    }
}

@Composable
private fun RibbonTab(label: String, chosen: Boolean, onClick: () -> Unit) {
    val palette = colours
    val accent = palette.accent
    Box(
        Modifier
            .clickable(onClick = onClick)
            .drawBehind {
                if (chosen) {
                    val y = size.height - 1.5.dp.toPx()
                    drawLine(accent, Offset(6.dp.toPx(), y), Offset(size.width - 6.dp.toPx(), y), 3.dp.toPx())
                }
            }
            .padding(horizontal = 14.dp, vertical = 10.dp),
    ) {
        Text(
            label,
            color = if (chosen) palette.text else palette.textSecondary,
            fontSize = 15.sp,
            fontWeight = if (chosen) FontWeight.SemiBold else FontWeight.Normal,
        )
    }
}

/** A captioned group of the ribbon, as the desktop's: its tools, then its name under them. */
@Composable
private fun Group(caption: String, content: @Composable () -> Unit) {
    val palette = colours
    Row(Modifier.fillMaxHeight()) {
        Column(
            Modifier.fillMaxHeight().padding(horizontal = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Row(Modifier.weight(1f), verticalAlignment = Alignment.CenterVertically) { content() }
            Text(caption, color = palette.textMuted, fontSize = 12.sp)
        }
        Box(Modifier.padding(vertical = 6.dp).width(1.dp).fillMaxHeight().background(palette.border))
    }
}

/** A large ribbon button: a big icon over its label. */
@Composable
private fun BigButton(
    icon: String,
    label: String,
    onClick: () -> Unit,
    enabled: Boolean = true,
    checked: Boolean = false,
    width: Dp = 64.dp,
) {
    val palette = colours
    Column(
        Modifier
            .widthIn(min = width)
            .clip(RoundedCornerShape(4.dp))
            .background(if (checked) palette.accentSubtle else Color.Transparent)
            .clickable(enabled = enabled, onClick = onClick)
            .semantics { contentDescription = label }
            .padding(horizontal = 8.dp, vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        ToolIcon(icon, 28.dp, if (enabled) palette.text else palette.textMuted)
        Text(label, color = if (enabled) palette.text else palette.textMuted, fontSize = 13.sp)
    }
}

/** The Write tab: the desktop's tools, shown but not yet working on Android. */
@Composable
private fun WriteTab(state: AppState) {
    val later = stringResource(R.string.editing_later)
    Group(stringResource(R.string.group_clipboard)) {
        BigButton("paste", stringResource(R.string.paste), { state.flash(later) }, enabled = false)
        Column {
            ToolButton("cut", stringResource(R.string.cut), {}, label = stringResource(R.string.cut), enabled = false)
            ToolButton("copy", stringResource(R.string.copy), {}, label = stringResource(R.string.copy), enabled = false)
        }
    }
    Group(stringResource(R.string.group_words)) {
        BigButton("lyrics", stringResource(R.string.lyrics), {}, enabled = false)
    }
    Group(stringResource(R.string.group_history)) {
        Column {
            ToolButton("undo", stringResource(R.string.undo), {}, label = stringResource(R.string.undo), enabled = false)
            ToolButton("redo", stringResource(R.string.redo), {}, label = stringResource(R.string.redo), enabled = false)
        }
    }
    EditingLater()
}

@Composable
private fun EditingLater() {
    Box(Modifier.fillMaxHeight().padding(horizontal = 16.dp), contentAlignment = Alignment.CenterStart) {
        Text(stringResource(R.string.editing_later), color = colours.textMuted, fontSize = 14.sp)
    }
}

/** The View tab: zoom, how the score is shown, turning pages, and the text panel. */
@Composable
private fun ViewTab(state: AppState) {
    val sheets = state.sheets
    val view = state.view
    Group(stringResource(R.string.group_zoom)) {
        BigButton("zoom_out", stringResource(R.string.smaller), {
            sheets?.let { view.zoomBy(it, 1 / 1.25f, view.width / 2f, view.height / 2f) }
        }, enabled = sheets != null)
        BigButton("zoom_in", stringResource(R.string.larger), {
            sheets?.let { view.zoomBy(it, 1.25f, view.width / 2f, view.height / 2f) }
        }, enabled = sheets != null)
        BigButton("pages", stringResource(R.string.fit), {
            view.fitting = true
            sheets?.let(view::fit)
        }, enabled = sheets != null, checked = view.fitting)
    }
    Group(stringResource(R.string.group_show)) {
        BigButton("pages", stringResource(R.string.show_pages), {}, checked = true)
        BigButton("scroll", stringResource(R.string.show_scroll), {}, enabled = false)
        BigButton("follow", stringResource(R.string.show_follow), {}, enabled = false)
    }
    Group(stringResource(R.string.group_pages)) {
        BigButton("back", "", { sheets?.let { view.turnPage(it, -1) } }, enabled = sheets != null, width = 44.dp)
        Text(
            if (sheets == null) "" else stringResource(R.string.page_of, view.currentPage(sheets) + 1, sheets.pages.size),
            Modifier.padding(horizontal = 6.dp),
            color = colours.text,
            fontSize = 14.sp,
        )
        BigButton("forward", "", { sheets?.let { view.turnPage(it, 1) } }, enabled = sheets != null, width = 44.dp)
    }
    Group(stringResource(R.string.group_text)) {
        BigButton("panel", stringResource(R.string.text), state::toggleText, checked = state.showText)
    }
}

/** The tab on the divide that slides the text away and back, as the desktop's. */
@Composable
private fun SlideTab(state: AppState) {
    val palette = colours
    Box(Modifier.fillMaxHeight().width(14.dp).background(palette.window), contentAlignment = Alignment.Center) {
        Box(
            Modifier
                .width(14.dp)
                .height(56.dp)
                .clip(RoundedCornerShape(topEnd = 7.dp, bottomEnd = 7.dp))
                .background(palette.accent)
                .clickable(onClick = state::toggleText)
                .semantics { contentDescription = "Text" },
            contentAlignment = Alignment.Center,
        ) {
            Text(if (state.showText) "‹" else "›", color = palette.onAccent, fontSize = 16.sp, fontWeight = FontWeight.Bold)
        }
    }
}

/** The score's LilyPond text, coloured as the desktop's editor colours it; read only for now. */
@Composable
private fun TextPanel(text: String, modifier: Modifier) {
    val palette = colours
    val coloured = remember(text, palette) { highlight(text, palette.syntax, palette.text) }
    Box(
        modifier
            .background(palette.surface)
            .verticalScroll(rememberScrollState())
            .horizontalScroll(rememberScrollState())
            .padding(12.dp),
    ) {
        Text(coloured, fontFamily = FontFamily.Monospace, fontSize = 14.sp, lineHeight = 20.sp)
    }
}

private val Token = Regex("""%\{[\s\S]*?%\}|%[^\n]*|"(?:\\.|[^"\\])*"|\\[A-Za-z][A-Za-z-]*|#'?[^\s{}()]+|\d+|[{}<>]""")

/** LilyPond text with comments, strings, commands, Scheme, numbers and braces coloured. */
fun highlight(text: String, syntax: Syntax, plain: Color): AnnotatedString = buildAnnotatedString {
    var at = 0
    for (match in Token.findAll(text)) {
        withStyle(SpanStyle(color = plain)) { append(text, at, match.range.first) }
        val word = match.value
        val style = when {
            word.startsWith("%") -> SpanStyle(color = syntax.comment, fontStyle = FontStyle.Italic)
            word.startsWith("\"") -> SpanStyle(color = syntax.string)
            word.startsWith("\\") -> SpanStyle(color = syntax.command, fontWeight = FontWeight.SemiBold)
            word.startsWith("#") -> SpanStyle(color = syntax.scheme)
            word[0].isDigit() -> SpanStyle(color = syntax.number)
            else -> SpanStyle(color = syntax.brace)
        }
        withStyle(style) { append(word) }
        at = match.range.last + 1
    }
    withStyle(SpanStyle(color = plain)) { append(text, at, text.length) }
}
