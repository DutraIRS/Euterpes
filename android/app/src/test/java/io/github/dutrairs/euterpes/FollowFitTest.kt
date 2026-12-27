package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

/** The size follow gives its one line of music. */
class FollowFitTest {
    /** The zoom of a line 40 spaces high, on paper 100 wide, in a view of 1000 pixels across. */
    private fun zoomIn(high: Int): Float {
        val sheets = Sheets(900f, 40f, listOf(emptyList()), emptyList(), view = FOLLOW, paper = 100f)
        return ScoreViewState().apply {
            width = 1000
            height = high
            fit(sheets)
        }.zoom
    }

    @Test
    fun aViewHighEnoughHasThePaperAcrossIt() = assertEquals(10f, zoomIn(600), 0.01f)

    @Test
    fun aLowViewHasTheWholeLineInIt() = assertEquals(8f, zoomIn(320), 0.01f)

    @Test
    fun aViewTooLowForItKeepsTheMusicReadable() =
        assertEquals(10f * ScoreViewState.LEAST_FOLLOW, zoomIn(100), 0.01f)
}
