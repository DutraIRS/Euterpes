package io.github.dutrairs.euterpes

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.flow.drop

/** The pages of Tools, from left to right: swiping left leads from the Tuner to the Metronome. */
enum class Tool(val icon: String, val label: Int) {
    TUNER("fork", R.string.page_tuner),
    METRONOME("metronome", R.string.page_metronome),
}

/**
 * Tools: the Tuner and the Metronome side by side, a swipe from one to the other, under a title
 * that switches between them and marks the one shown. A phone has the title in its top bar.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ToolsPage(state: AppState) {
    val pager = rememberPagerState(initialPage = state.tool.ordinal) { Tool.entries.size }
    LaunchedEffect(state.tool) {
        if (pager.targetPage != state.tool.ordinal) pager.animateScrollToPage(state.tool.ordinal)
    }
    LaunchedEffect(pager) {
        // Where a swipe came to rest; the page it began with is already the chosen one.
        snapshotFlow { pager.settledPage }.drop(1).collect { state.tool = Tool.entries[it] }
    }
    Column(Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally) {
        if (!LocalCompact.current) ToolsTitle(state, Modifier.padding(top = 16.dp).widthIn(max = 420.dp))
        HorizontalPager(pager, Modifier.weight(1f).fillMaxWidth()) { index ->
            when (Tool.entries[index]) {
                Tool.METRONOME -> MetronomePage(state)
                Tool.TUNER -> TunerPage(state)
            }
        }
    }
}

/** The title of Tools: its two pages' names, the one shown lit; a tap shows the other. */
@Composable
fun ToolsTitle(state: AppState, modifier: Modifier = Modifier) {
    val palette = colours
    val round = RoundedCornerShape(20.dp)
    Row(
        modifier
            .fillMaxWidth()
            .clip(round)
            .background(palette.surfaceAlt)
            .border(1.dp, palette.border, round)
            .padding(3.dp),
    ) {
        for (tool in Tool.entries) {
            val chosen = state.tool == tool
            Box(
                Modifier
                    .weight(1f)
                    .clip(round)
                    .background(if (chosen) palette.accent else Color.Transparent)
                    .selectable(selected = chosen, role = Role.Tab) { state.tool = tool }
                    .heightIn(min = 34.dp)
                    .padding(horizontal = 12.dp, vertical = 6.dp),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    stringResource(tool.label),
                    color = if (chosen) palette.onAccent else palette.textSecondary,
                    fontSize = 16.sp,
                    fontWeight = if (chosen) FontWeight.SemiBold else FontWeight.Normal,
                    textAlign = TextAlign.Center,
                    maxLines = 1,
                )
            }
        }
    }
}
