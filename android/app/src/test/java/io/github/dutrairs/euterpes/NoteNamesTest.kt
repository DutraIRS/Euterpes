package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Test

/** The three ways of naming notes, as the desktop's euterpes/core/naming.py. */
class NoteNamesTest {
    @Test
    fun letters_are_left_as_they_are() {
        assertEquals("B♭4", named("B♭4", LETTERS))
        assertEquals("F♯", named("F♯", LETTERS))
    }

    @Test
    fun solfege_names_every_letter_by_its_syllable() {
        assertEquals("La4", named("A4", SOLFEGE))
        assertEquals("Fa♯", named("F♯", SOLFEGE))
        assertEquals("Si♭", named("B♭", SOLFEGE))
    }

    @Test
    fun german_letters_call_b_h_and_b_flat_b() {
        assertEquals("H4", named("B4", GERMAN))
        assertEquals("B", named("B♭", GERMAN))
        assertEquals("B3", named("B♭3", GERMAN))
        assertEquals("A♯4", named("A♯4", GERMAN))
        assertEquals("C", named("C", GERMAN))
    }

    @Test
    fun words_that_are_not_note_names_are_left_alone() {
        assertEquals("Bass", named("Bass", GERMAN))
        assertEquals("", named("", SOLFEGE))
        assertEquals("Do", named("Do", SOLFEGE))
    }
}
