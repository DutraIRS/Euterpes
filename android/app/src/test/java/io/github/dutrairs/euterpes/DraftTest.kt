package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

class DraftTest {
    @get:Rule
    val folder = TemporaryFolder()

    private val draft = Draft(
        title = "Étude 𝄞",
        text = "% " + "é".repeat(100_000) + "\r\n{ d'1 }\n", // longer than writeUTF could hold
        savedText = "{ c'1 }\n",
        annotations = listOf("""{"number":1,"kind":"text","text":"a\nb"}""", """{"number":2}"""),
        savedAnnotations = emptyList(),
        owner = "romantic/chopin/etude",
        file = "content://documents/etude.ly",
        included = "/data/included/songs",
        countedIn = "{ b1 }\n",
    )

    private fun store() = DraftStore(File(folder.root, "draft"))

    @Test
    fun a_draft_comes_back_as_it_was_kept() {
        assertEquals(draft, decodeDraft(encodeDraft(draft)))
        val bare = Draft("", "", "", emptyList(), emptyList(), "", "")
        assertEquals(bare, decodeDraft(encodeDraft(bare)))
    }

    @Test
    fun a_draft_kept_by_an_older_version_still_comes_back() {
        // The first layout had neither the folder of the included files at its end nor, after
        // it, the text the annotations count in; the second had the folder.
        val bare = Draft("T", "{ c'1 }", "", emptyList(), emptyList(), "", "")
        val bytes = encodeDraft(bare)
        assertEquals(bare, decodeDraft(bytes.copyOf(bytes.size - 8).also { it[3] = 1 }))
        val including = bare.copy(included = "/songs")
        val second = encodeDraft(including)
        assertEquals(including, decodeDraft(second.copyOf(second.size - 4).also { it[3] = 2 }))
    }

    @Test
    fun bytes_that_are_not_a_whole_draft_are_none() {
        val bytes = encodeDraft(draft)
        assertNull(decodeDraft(ByteArray(0)))
        assertNull(decodeDraft("not a draft at all".toByteArray()))
        assertNull(decodeDraft(bytes.copyOf(bytes.size - 1)))
        assertNull(decodeDraft(bytes + 0.toByte()))
        // A length far past the end asks for no memory.
        assertNull(decodeDraft(bytes.copyOf(4) + byteArrayOf(127, -1, -1, -1)))
    }

    @Test
    fun a_recorded_scanned_or_imported_score_is_unsaved_from_the_start() {
        val text = "{ c'1 }"
        assertTrue(unsavedChanges(text, savedTextOf(text, kept = false), emptyList(), emptyList()))
        assertFalse(unsavedChanges(text, savedTextOf(text, kept = true), emptyList(), emptyList()))
        assertTrue(unsavedChanges(text, text, listOf("{}"), emptyList()))
    }

    @Test
    fun the_next_run_reads_the_draft_left() {
        val first = store()
        assertNull(first.read())
        first.keep(draft, first.ticket())
        assertEquals(draft, store().read())
        assertEquals(listOf("draft"), folder.root.list()?.toList()) // nothing half written beside it
    }

    @Test
    fun saved_or_discarded_the_draft_goes() {
        val store = store()
        store.keep(draft, store.ticket())
        store.keep(null, store.ticket())
        assertNull(store.read())
    }

    @Test
    fun a_draft_left_is_removed_only_once_it_was_shown() {
        val first = store()
        first.keep(draft, first.ticket())

        val unshown = store()
        unshown.keep(null, unshown.ticket())
        assertEquals(draft, unshown.read())

        val shown = store()
        shown.shown()
        shown.keep(null, shown.ticket())
        assertNull(shown.read())
    }

    @Test
    fun a_write_that_waited_does_not_replace_a_later_one() {
        val store = store()
        val early = store.ticket()
        val late = store.ticket()
        store.keep(draft.copy(text = "later"), late)
        store.keep(draft.copy(text = "earlier"), early)
        assertEquals("later", store.read()?.text)
        store.keep(null, early)
        assertEquals("later", store.read()?.text)
    }
}
