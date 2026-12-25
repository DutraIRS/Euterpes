package io.github.dutrairs.euterpes

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.concurrent.atomic.AtomicLong

/**
 * The open score with its unsaved changes, as it is kept in the app's private storage: Android
 * may close the app in the background, or make its window again, at any time.
 *
 * @property owner the library piece Save writes to, its path from the library's root, or "".
 * @property file the address of the LilyPond file opened in place, which Save writes to, or "".
 * @property included the folder of the copies of the files the score includes, or "".
 * @property countedIn the text whose notes the annotations count, where the latest typing has not
 *   moved them yet, or "".
 */
data class Draft(
    val title: String,
    val text: String,
    val savedText: String,
    val annotations: List<String>,
    val savedAnnotations: List<String>,
    val owner: String,
    val file: String,
    val included: String = "",
    val countedIn: String = "",
)

/**
 * The text a score just shown counts as saved with: its own when it is [kept] somewhere already
 * (a file, a library piece, an untouched new score), and none for one that is nowhere yet (a
 * recording, a scanned page, an imported file), which is unsaved from the start, as on the
 * desktop.
 */
fun savedTextOf(text: String, kept: Boolean): String = if (kept) text else ""

/** Whether a score has changes that Save has not written. */
fun unsavedChanges(
    text: String,
    savedText: String,
    annotations: List<String>,
    savedAnnotations: List<String>,
): Boolean = text != savedText || annotations != savedAnnotations

/**
 * What a draft's file begins with: "Eu", and the number of its layout. Each layout is the one
 * before with a text more at its end: the second brought [Draft.included], the third
 * [Draft.countedIn].
 */
private const val DRAFT_LAYOUT = 0x45750003
private const val FIRST_DRAFT_LAYOUT = 0x45750001

/** A draft as the bytes of its file: each text as its length and its UTF-8. */
fun encodeDraft(draft: Draft): ByteArray {
    val bytes = ByteArrayOutputStream()
    DataOutputStream(bytes).use { out ->
        fun text(value: String) {
            val encoded = value.toByteArray(Charsets.UTF_8)
            out.writeInt(encoded.size)
            out.write(encoded)
        }
        fun list(values: List<String>) {
            out.writeInt(values.size)
            for (value in values) text(value)
        }
        out.writeInt(DRAFT_LAYOUT)
        text(draft.title)
        text(draft.text)
        text(draft.savedText)
        list(draft.annotations)
        list(draft.savedAnnotations)
        text(draft.owner)
        text(draft.file)
        text(draft.included)
        text(draft.countedIn)
    }
    return bytes.toByteArray()
}

/** The draft written in [bytes], or null when they are not one, or not a whole one. */
fun decodeDraft(bytes: ByteArray): Draft? = try {
    val input = DataInputStream(ByteArrayInputStream(bytes))
    // No length or count can be more than the bytes left: a damaged one asks for no memory.
    fun count(): Int {
        val found = input.readInt()
        if (found < 0 || found > input.available()) throw IOException("not a draft")
        return found
    }
    fun text(): String {
        val encoded = ByteArray(count())
        input.readFully(encoded)
        return String(encoded, Charsets.UTF_8)
    }
    fun list(): List<String> = List(count()) { text() }
    val layout = input.readInt()
    if (layout !in FIRST_DRAFT_LAYOUT..DRAFT_LAYOUT) {
        null
    } else {
        var draft = Draft(text(), text(), text(), list(), list(), text(), text())
        if (layout > FIRST_DRAFT_LAYOUT) draft = draft.copy(included = text())
        if (layout == DRAFT_LAYOUT) draft = draft.copy(countedIn = text())
        draft.takeIf { input.available() == 0 }
    }
} catch (_: IOException) {
    null
}

/**
 * The one draft on disk, written whole or not at all. Each write is given a [ticket] when it is
 * asked for, so that one still waiting on another thread never replaces a later one.
 */
class DraftStore(private val file: File) {
    private val issued = AtomicLong()
    private var written = 0L

    /** Whether the draft on disk was shown or written here: only then may it be removed. */
    private var held = false

    fun ticket(): Long = issued.incrementAndGet()

    /** The draft kept, or null when there is none or it cannot be read. */
    @Synchronized
    fun read(): Draft? = try {
        if (file.isFile) decodeDraft(file.readBytes()) else null
    } catch (_: IOException) {
        null
    }

    /** The draft read is on the screen again: it goes once saved or discarded. */
    @Synchronized
    fun shown() {
        held = true
    }

    /**
     * Keep [draft]; with null, remove the one shown or written here. A draft left by an earlier
     * run that could not be shown stays, to be tried again.
     *
     * @throws IOException if it cannot be written; the one before then stays whole.
     */
    @Synchronized
    fun keep(draft: Draft?, ticket: Long) {
        if (ticket < written) return
        written = ticket
        if (draft == null) {
            if (held) file.delete()
            held = false
            return
        }
        file.parentFile?.mkdirs()
        val part = File(file.path + ".part")
        try {
            FileOutputStream(part).use {
                it.write(encodeDraft(draft))
                it.fd.sync()
            }
            Files.move(part.toPath(), file.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
        } finally {
            part.delete()
        }
        held = true
    }
}
