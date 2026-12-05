package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

class PhysicalPageScaleTest {
    @Test
    fun orchestra_staff_scale_keeps_physical_paper_size() {
        val space = 7f / 6f
        val sheets = Sheets(
            210f / space, 297f / space, listOf(emptyList()), emptyList(),
            spaceMm = space,
        )
        assertEquals(PagePoints(595, 842), pagePoints(sheets))
    }
}
