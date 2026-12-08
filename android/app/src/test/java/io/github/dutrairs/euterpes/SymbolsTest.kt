package io.github.dutrairs.euterpes

import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.input.TextFieldValue
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SymbolsTest {
    @Test
    fun an_emoji_is_one_character_with_its_modifiers() {
        assertEquals(listOf("♩", "🎵", "❤️", "😮‍💨", "a"), symbolCharacters("♩🎵❤️😮‍💨a"))
    }

    @Test
    fun every_tab_is_split_into_characters_seen_whole() {
        for ((_, chars) in SymbolSets) {
            val found = symbolCharacters(chars)
            assertEquals(chars, found.joinToString(""))
            assertTrue(found.none { it.startsWith("️") || it.startsWith("‍") })
        }
        // The desktop's emoji tab, counted as the desktop counts it.
        assertEquals(91,symbolCharacters(SymbolSets[EMOJI_SET].second).size)
    }

    @Test
    fun a_symbol_goes_where_the_cursor_is() {
        assertEquals(TextFieldValue("a♩b", TextRange(2)), inserted(TextFieldValue("ab", TextRange(1)), "♩"))
        assertEquals(TextFieldValue("x🎵", TextRange(3)), inserted(TextFieldValue("xyz", TextRange(1, 3)), "🎵"))
    }

    @Test
    fun the_tempo_mark_as_the_desktop_gives_it() {
        assertEquals("tempo 132 Allegro", tempoCommand("Allegro", 132))
        assertEquals("tempo - Allegro", tempoCommand(" Allegro ", null))
        assertEquals("tempo 96", tempoCommand("", 96))
        assertEquals("tempo -", tempoCommand("", null))
    }

    @Test
    fun every_tempo_word_has_its_speed() {
        assertEquals(TEMPO_WORDS.toSet(), TEMPO_SPEEDS.keys)
        assertTrue(TEMPO_SPEEDS.values.all { it in TEMPO_NUMBERS })
    }
}
