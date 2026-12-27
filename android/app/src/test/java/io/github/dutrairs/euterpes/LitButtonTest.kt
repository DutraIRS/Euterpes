package io.github.dutrairs.euterpes

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LitButtonTest {
    private val palette = PaletteData(
        listOf(SymbolGroup("Time", "score", listOf("time 3/4", "time 6/8", "time other").map { Symbol(it, "", "", "") })),
        emptyList(),
    )

    @Test
    fun only_the_button_of_the_tool_in_hand_is_lit() {
        assertTrue(palette.isLit("time 3/4", "time 3/4"))
        assertFalse(palette.isLit("time 6/8", "time 3/4"))
        assertFalse(palette.isLit("time other", "time 3/4"))
    }

    @Test
    fun another_metre_is_lit_while_what_was_written_is_in_hand() {
        assertTrue(palette.isLit("time other", "time 3+2/8"))
        assertFalse(palette.isLit("time other", "key g \\major"))
    }

    @Test
    fun nothing_is_lit_with_no_tool_in_hand() {
        assertFalse(palette.isLit("time 3/4", null))
        assertFalse(palette.isLit("time other", null))
    }
}
