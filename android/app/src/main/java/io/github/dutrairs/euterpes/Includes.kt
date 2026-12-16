package io.github.dutrairs.euterpes

import android.content.ContentResolver
import android.net.Uri
import android.provider.DocumentsContract
import java.io.File
import java.io.InputStream
import org.json.JSONObject

/*
 * The files a score opened from the phone's storage names in its \include. Android lets the app
 * read only the file the player chose, so the others are copied into the app's private storage
 * once the player lets it read their folder, or chooses them.
 */

/** The folder of the copies, in the app's private storage that is left out of backups. */
const val INCLUDED = "included"

/** Where the score stands among copies of files chosen one by one: deep enough for a `../`. */
const val PICKED = "picked/a/b/c"

/** The largest file copied, as the core reads no larger one, and the most files for a score. */
private const val MAX_INCLUDED_BYTES = 4_000_000
private const val MAX_INCLUDED_FILES = 50

/**
 * The question for the files a score includes: [source] is the score's address, [missing] has for
 * each file the places looked for it from the score's folder, and [again] says that a folder or
 * files chosen did not hold them.
 */
class MissingIncludes(val source: Uri, val missing: List<List<String>>, val again: Boolean, val shown: Int) {
    /** The files as their includes name them, for the question. */
    val names: String get() = missing.map { it.last() }.distinct().joinToString(", ")
}

/** What the core did not find of what the score it just read includes. */
fun missingFiles(read: JSONObject): List<List<String>> {
    val files = read.optJSONArray("missing") ?: return emptyList()
    return (0 until files.length()).map { at ->
        val places = files.getJSONArray(at)
        (0 until places.length()).map { places.getString(it) }
    }
}

/**
 * The folder of the document [id] within the folder [tree], both as their ids in Android's
 * storage ("primary:Music/songs/a.ly" in "primary:Music" gives "songs"), or null when the ids do
 * not say that one holds the other.
 */
fun folderWithin(tree: String, id: String): String? {
    val start = if (tree.endsWith(":") || tree.endsWith("/")) tree else "$tree/"
    if (!id.startsWith(start)) return null
    return id.removePrefix(start).substringBeforeLast('/', "")
}

/** [place] as seen from [folder], both from one root, or null when it leads out of the root. */
fun resolvePlace(folder: String, place: String): String? {
    val parts = ArrayList<String>()
    for (part in folder.split('/') + place.split('/')) {
        when (part) {
            "", "." -> Unit
            ".." -> if (parts.isEmpty()) return null else parts.removeAt(parts.lastIndex)
            else -> parts.add(part)
        }
    }
    return parts.joinToString("/").ifEmpty { null }
}

/** The copies of the files the open score includes, under [root], by their paths from it. */
class IncludedFiles(private val root: File) {
    private var kept = 0

    /** Forget the copies: another score is opened. */
    fun clear() {
        root.deleteRecursively()
        kept = 0
    }

    /** The folder the score counts as standing in, made if need be. */
    fun folder(within: String): File = File(root, within).apply { mkdirs() }

    /** Where among the copies the score stands whose folder is [folder], or null for another. */
    fun within(folder: String): String? {
        val inside = File(folder)
        return if (inside.startsWith(root)) inside.toRelativeString(root) else null
    }

    /** Keep what [source] holds as the file at [path]; false when it is too large or one too many. */
    fun keep(path: String, source: InputStream): Boolean {
        if (kept >= MAX_INCLUDED_FILES) return false
        val bytes = readAtMost(source, MAX_INCLUDED_BYTES) ?: return false
        val file = File(root, path)
        if (file.isFile && file.readBytes().contentEquals(bytes)) return false // nothing new
        file.parentFile?.mkdirs()
        file.writeBytes(bytes)
        kept++
        return true
    }

    private fun readAtMost(source: InputStream, most: Int): ByteArray? {
        val read = java.io.ByteArrayOutputStream()
        val buffer = ByteArray(64 * 1024)
        while (true) {
            val count = source.read(buffer)
            if (count < 0) return read.toByteArray()
            if (read.size() + count > most) return null
            read.write(buffer, 0, count)
        }
    }

    /**
     * Copy the files of [missing] that the folder [tree] holds, the score standing [within] it;
     * how many were copied.
     */
    fun fetch(resolver: ContentResolver, tree: Uri, within: String, missing: List<List<String>>): Int {
        val files = TreeFiles(resolver, tree)
        var copied = 0
        for (places in missing) {
            for (path in places.mapNotNull { resolvePlace(within, it) }) {
                val found = files.find(path) ?: continue
                if (copy(resolver, found, path)) copied++
                break
            }
        }
        return copied
    }

    /**
     * Copy the files of [missing] that are among those chosen, matched by their names, the score
     * standing [within] the copies; how many were copied.
     */
    fun take(resolver: ContentResolver, chosen: Map<String, Uri>, within: String, missing: List<List<String>>): Int {
        var copied = 0
        for (places in missing) {
            val found = chosen[places.last().substringAfterLast('/')] ?: continue
            val path = places.firstNotNullOfOrNull { resolvePlace(within, it) } ?: continue
            if (copy(resolver, found, path)) copied++
        }
        return copied
    }

    private fun copy(resolver: ContentResolver, from: Uri, path: String): Boolean =
        runCatching { resolver.openInputStream(from)?.use { keep(path, it) } }.getOrNull() == true
}

/** The files of a folder the player let the app read, found by their paths from it. */
private class TreeFiles(private val resolver: ContentResolver, private val tree: Uri) {
    private val listed = HashMap<String, Map<String, String>>()

    fun find(path: String): Uri? {
        var id = DocumentsContract.getTreeDocumentId(tree)
        for (name in path.split('/')) id = children(id)[name] ?: return null
        return DocumentsContract.buildDocumentUriUsingTree(tree, id)
    }

    /** The names in the folder [id], with the ids of what bears them. */
    private fun children(id: String): Map<String, String> = listed.getOrPut(id) {
        val asked = arrayOf(DocumentsContract.Document.COLUMN_DISPLAY_NAME, DocumentsContract.Document.COLUMN_DOCUMENT_ID)
        val names = HashMap<String, String>()
        runCatching {
            val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, id)
            resolver.query(children, asked, null, null, null)?.use {
                while (it.moveToNext()) names[it.getString(0)] = it.getString(1)
            }
        }
        names
    }
}
