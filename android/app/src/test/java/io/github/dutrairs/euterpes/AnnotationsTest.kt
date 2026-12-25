package io.github.dutrairs.euterpes

import androidx.compose.ui.geometry.Offset
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AnnotationsTest {
    @Test
    fun distanceHandlesDotsSegmentsAndEndpoints() {
        assertTrue(strokeDistance(Offset.Zero, emptyList()).isInfinite())
        assertEquals(5f, strokeDistance(Offset(3f, 4f), listOf(Offset.Zero)), 0.001f)
        val line = listOf(Offset.Zero, Offset(10f, 0f))
        assertEquals(3f, strokeDistance(Offset(5f, 3f), line), 0.001f)
        assertEquals(5f, strokeDistance(Offset(13f, 4f), line), 0.001f)
        assertEquals(5f, strokeDistance(Offset(3f, 4f), listOf(Offset.Zero, Offset.Zero)), 0.001f)
    }

    @Test
    fun marksChangeOnTheSheetsThatShowThem() {
        val stroke = AnnotationMark(1, "ink", 0, listOf(Offset(1f, 2f), Offset(3f, 4f)), "", "", "", 0.2f, 1f)
        val sheets = Sheets(100f, 100f, listOf(emptyList(), emptyList()), emptyList(), annotations = listOf(stroke))
        assertEquals(listOf(stroke), sheets.annotations)
        sheets.annotations = sheets.annotations.map { it.moved(1, Offset(10f, -1f)) }
        assertEquals(1, sheets.annotations.single().page)
        assertEquals(listOf(Offset(11f, 1f), Offset(13f, 3f)), sheets.annotations.single().points)
        assertEquals("ink", sheets.annotations.single().kind)
    }
}
