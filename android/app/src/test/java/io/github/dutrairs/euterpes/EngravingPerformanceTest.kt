package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.system.measureNanoTime

class EngravingPerformanceTest {
    @Test
    fun follow_only_returns_items_in_the_window() {
        val left = GlyphItem(2f, 4f, "a", 1f)
        val near = LineItem(100f, 0f, 140f, 8f, 0.1f)
        val far = GlyphItem(9000f, 4f, "b", 1f)
        val spanning = LineItem(0f, 0f, 10_000f, 0f, 0.1f)
        val sheets = Sheets(10_000f, 20f, listOf(listOf(left, near, far, spanning)), emptyList())

        val visible = sheets.visible(0, 110f, 130f, 0f, 20f, follow = true)

        assertEquals(listOf(near, spanning), visible)
    }

    @Test
    fun scroll_only_returns_items_near_the_vertical_window() {
        val top = TextItem(0f, 2f, "top", 1f, 'l', 'r', 0f)
        val near = GlyphItem(5f, 500f, "a", 1f)
        val bottom = TextItem(0f, 9000f, "bottom", 1f, 'l', 'r', 0f)
        val sheets = Sheets(100f, 10_000f, listOf(listOf(top, near, bottom)), emptyList())

        assertEquals(
            listOf(near),
            sheets.visible(0, 0f, 100f, 480f, 520f, follow = false),
        )
    }

    @Test
    fun rise_uses_the_cursor_row_before_a_time() {
        val rows = (0..10_000).map {
            CursorRow(it.toFloat(), 0, 0, it.toFloat(), 0f, 10f, 0)
        }
        val sheets = Sheets(20_000f, 10f, listOf(emptyList()), rows)

        assertTrue(sheets.riseAt(9_999.5f) > 0f)
        assertEquals(0f, sheets.riseAt(10_001f), 0f)
    }

    @Test
    fun pdf_uses_the_engraved_paper_dimensions() {
        val a4 = Sheets(210 / 1.75f, 297 / 1.75f, listOf(emptyList()), emptyList())
        val landscape = Sheets(297 / 1.75f, 210 / 1.75f, listOf(emptyList()), emptyList())

        assertEquals(PagePoints(595, 842), pagePoints(a4))
        assertEquals(PagePoints(842, 595), pagePoints(landscape))
    }

    @Test
    fun indexed_follow_benchmark_limits_each_frame_to_its_window() {
        val items = (0 until 50_000).map { at ->
            GlyphItem(at.toFloat(), 4f, "a", 1f, event = at)
        }
        var lookupNanos = 0L
        val buildNanos = measureNanoTime {
            val index = PrimitiveIndex(items, byX = true)
            repeat(100) { frame ->
                val start = frame * 400f
                lookupNanos += measureNanoTime {
                    assertTrue(index.visible(start, start + 64f).size < 100)
                }
            }
        }
        println("PrimitiveIndex build=${buildNanos / 1_000_000}ms lookups=${lookupNanos / 1000}us")
    }
}
