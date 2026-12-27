package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** The music in view, kept there while the score is laid out or shown another way. */
class KeptPlaceTest {
    /** Three lines of music down one long sheet, at 0, 5 and 10 s. */
    private fun sheets(wide: Float, apart: Float) = Sheets(
        width = wide,
        height = 4 * apart,
        pages = listOf(emptyList()),
        cursor = (0..2).map { CursorRow(it * 5f, 0, it, 10f, (it + 1) * apart, (it + 1) * apart + 8f, it + 1) },
        view = SCROLL,
    )

    private fun view(sheets: Sheets) = ScoreViewState().apply {
        width = 500
        height = 300
        fit(sheets)
    }

    @Test
    fun theTopOfTheScoreIsNoPlaceToKeep() {
        val sheets = sheets(100f, 60f)
        assertNull(view(sheets).momentShown(sheets))
    }

    @Test
    fun theFirstLineNotYetPastIsTheOneShown() {
        val sheets = sheets(100f, 60f)
        val view = view(sheets)
        view.scrollY = 67f * view.zoom // the first line's last space is still in view
        assertEquals(0f, view.momentShown(sheets))
        view.scrollY = 69f * view.zoom
        assertEquals(5f, view.momentShown(sheets))
    }

    @Test
    fun theSameLineComesFirstInAnotherLayout() {
        val before = sheets(100f, 60f)
        val view = view(before)
        view.scrollY = 100f * view.zoom
        val moment = view.momentShown(before)!!
        val after = sheets(150f, 90f)
        view.fit(after)
        view.showFrom(after, moment)
        assertEquals(moment, view.momentShown(after))
        assertEquals(ScoreViewState.REVEAL * view.zoom, view.sheetTop(after, 0) + 180f * view.zoom, 0.01f)
    }

    @Test
    fun aNarrowerViewKeepsWhatWasAtItsTop() {
        val sheets = sheets(100f, 60f)
        val view = view(sheets)
        view.scrollY = 100f * view.zoom
        view.width = 300
        view.fit(sheets)
        assertEquals(3f, view.zoom, 0.01f)
        assertEquals(100f * view.zoom, view.scrollY, 0.01f)
    }
}
