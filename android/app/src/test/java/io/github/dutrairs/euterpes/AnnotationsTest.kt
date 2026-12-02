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
}
