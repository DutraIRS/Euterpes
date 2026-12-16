package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

class IncludesTest {
    @get:Rule
    val folder = TemporaryFolder()

    @Test
    fun a_scores_folder_is_told_by_the_ids_of_androids_storage() {
        assertEquals("", folderWithin("primary:Music/songs", "primary:Music/songs/a.ly"))
        assertEquals("songs/old", folderWithin("primary:Music", "primary:Music/songs/old/a.ly"))
        assertEquals("Music", folderWithin("primary:", "primary:Music/a.ly"))
        assertNull(folderWithin("primary:Music", "primary:Musical/a.ly"))
        assertNull(folderWithin("primary:Music", "msf:123"))
    }

    @Test
    fun a_place_is_followed_from_the_scores_folder_and_never_above_the_root() {
        assertEquals("songs/tune.ily", resolvePlace("songs", "tune.ily"))
        assertEquals("common/style.ily", resolvePlace("songs", "../common/./style.ily"))
        assertEquals("tune.ily", resolvePlace("", "tune.ily"))
        assertNull(resolvePlace("songs", "../../style.ily"))
        assertNull(resolvePlace("", ".."))
    }

    @Test
    fun the_copies_stand_where_the_files_stood_and_go_with_the_next_score() {
        val copies = IncludedFiles(File(folder.root, INCLUDED))
        val score = copies.folder("songs")
        assertTrue(copies.keep("common/style.ily", "a = 1".byteInputStream()))
        assertEquals("a = 1", File(score, "../common/style.ily").readText())
        assertFalse(copies.keep("common/style.ily", "a = 1".byteInputStream())) // nothing new
        assertFalse(copies.keep("big.ily", ByteArray(4_000_001).inputStream()))
        assertEquals("songs", copies.within(score.path))
        assertNull(copies.within(folder.root.path))

        copies.clear()

        assertFalse(File(folder.root, INCLUDED).exists())
    }
}
