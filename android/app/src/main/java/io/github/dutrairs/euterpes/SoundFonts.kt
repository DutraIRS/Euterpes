package io.github.dutrairs.euterpes

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/** The bytes before the samples of a WAV file Python's `wave` writes: plain 16-bit PCM. */
internal const val WAV_HEADER = 44

/** A soundfont the desktop's list offers to download, as `soundfont_offers` gives it. */
class SoundfontOffer(
    val key: String,
    val name: String,
    val megabytes: Int,
    val licence: String,
    val file: String,
    val url: String,
    val sha256: String,
    val playful: Boolean,
)

/**
 * The player's own soundfonts, as the desktop's Options keeps them: files added from the
 * phone or downloaded from the desktop's list, kept in the app's folder; one chosen, with the
 * sound it plays. Each staff still plays its own General MIDI instrument when the soundfont
 * has it, as on the desktop. With none chosen, Android's built-in synthesiser plays the score.
 *
 * A download is the one time this part of the app goes on the internet, and only when the
 * player asks for one.
 */
class SoundFonts(
    private val state: AppState,
    private val context: Context,
    private val scope: CoroutineScope,
) {
    private val preferences = context.getSharedPreferences("euterpes", Context.MODE_PRIVATE)

    /** Where the soundfonts are kept. */
    val folder = File(context.filesDir, "soundfonts")

    /** Where sounds rendered with them are kept, to play again at once. */
    val sounds = File(context.cacheDir, "sounds")

    var installed by mutableStateOf(listed())
        private set

    /** The file name of the soundfont chosen; empty for the built-in sound. */
    var chosenName by mutableStateOf(preferences.getString(CHOSEN, "").orEmpty())
        private set

    /** The chosen sound, as `bank:program`. */
    var preset by mutableStateOf(preferences.getString(PRESET, "").orEmpty())
        private set

    /** The chosen soundfont's sounds, as `bank:program` and name. */
    var presets by mutableStateOf<List<Pair<String, String>>>(emptyList())
        private set
    var offers by mutableStateOf<List<SoundfontOffer>>(emptyList())
        private set

    /** The key of the offer being downloaded, and how far it is, 0 to 1. */
    var downloading by mutableStateOf<String?>(null)
        private set
    var downloaded by mutableFloatStateOf(0f)
        private set
    private var download: Job? = null

    /** The chosen soundfont's file, while it is there. */
    val chosen: File?
        get() = chosenName.takeIf { it.isNotEmpty() }?.let { File(folder, it) }?.takeIf { it.isFile }

    /** Read what is offered and the chosen soundfont's sounds, once Python is up. */
    suspend fun load() {
        // Downloads and copies the app was closed in the middle of: never to be finished, and big.
        withContext(Dispatchers.IO) { folder.listFiles { file -> file.name.endsWith(PARTIAL) }?.forEach { it.delete() } }
        offers = state.guarded { parseOffers(Core.call("soundfont_offers")) } ?: emptyList()
        val font = chosen
        if (font != null) readPresets(font) else if (chosenName.isNotEmpty()) remember("", "")
    }

    /** Play with this soundfont (a file name in [folder]), or with the built-in sound for "". */
    fun choose(name: String) = scope.launch {
        if (name.isEmpty()) {
            remember("", "")
            presets = emptyList()
        } else {
            val first = readPresets(File(folder, name)) ?: return@launch
            remember(name, first)
        }
        state.soundChanged()
    }

    fun choosePreset(key: String) {
        if (key == preset) return
        remember(chosenName, key)
        state.soundChanged()
    }

    /**
     * Copy a soundfont the player chose with the file picker into the folder and play with it.
     * It is copied beside the others first and takes its name only once it reads as a
     * soundfont: one of the same name already there stays untouched until then.
     */
    fun add(uri: Uri) = scope.launch {
        val name = (nameOf(uri) ?: "soundfont.sf2").let { if (it.lowercase().endsWith(".sf2")) it else "$it.sf2" }
        val target = File(folder, name.replace('/', '_'))
        val partial = File(folder, target.name + PARTIAL)
        try {
            withContext(Dispatchers.IO) {
                folder.mkdirs()
                context.contentResolver.openInputStream(uri)?.use { input ->
                    partial.outputStream().use { input.copyTo(it) }
                } ?: throw IOException(context.getString(R.string.not_read))
            }
            val first = readPresets(partial, target.name) ?: return@launch
            if (!partial.renameTo(target)) throw IOException(context.getString(R.string.not_written))
            remember(target.name, first)
            state.soundChanged()
        } catch (stopped: CancellationException) {
            throw stopped
        } catch (error: Exception) { // a file the picker no longer lets be read is refused, not fatal
            state.flash(context.getString(R.string.soundfont_unusable, error.message ?: error.toString()))
        } finally {
            partial.delete()
            installed = listed()
        }
    }

    /** Download an offer, check it is the very file the desktop's list names, and play with it. */
    fun download(offer: SoundfontOffer) {
        if (downloading != null) return
        downloading = offer.key
        downloaded = 0f
        download = scope.launch {
            val target = File(folder, offer.file)
            val partial = File(folder, offer.file + PARTIAL)
            try {
                withContext(Dispatchers.IO) { fetch(offer, partial) }
                if (!partial.renameTo(target)) throw IOException(context.getString(R.string.not_written))
                installed = listed()
                val first = readPresets(target)
                if (first != null) {
                    remember(target.name, first)
                    state.soundChanged()
                    state.flash(context.getString(R.string.soundfont_ready, offer.name))
                }
            } catch (stopped: CancellationException) {
                partial.delete()
                state.flash(context.getString(R.string.download_cancelled))
                throw stopped
            } catch (error: IOException) {
                partial.delete()
                state.flash(context.getString(R.string.download_failed, error.message ?: error.toString()))
            } finally {
                downloading = null
            }
        }
    }

    fun cancelDownload() {
        download?.cancel()
    }

    /** Delete a soundfont from the folder; the built-in sound plays if it was the chosen one. */
    fun delete(name: String) {
        if (name == chosenName) choose("")
        File(folder, name).delete()
        installed = listed()
    }

    /** The file's size in megabytes, as the list shows it. */
    fun megabytes(name: String): Long = ((File(folder, name).length() + 500_000) / 1_000_000).coerceAtLeast(1)

    private suspend fun fetch(offer: SoundfontOffer, partial: File) {
        folder.mkdirs()
        val connection = URL(offer.url).openConnection() as HttpURLConnection
        connection.connectTimeout = 20_000
        connection.readTimeout = 30_000
        // Android's own would name the phone's model and build; the desktop says no more than this.
        connection.setRequestProperty("User-Agent", "Euterpes")
        try {
            if (connection.responseCode !in 200..299) throw IOException("HTTP ${connection.responseCode}")
            val total = connection.contentLengthLong.takeIf { it > 0 } ?: (offer.megabytes * 1_000_000L)
            val digest = MessageDigest.getInstance("SHA-256")
            var done = 0L
            connection.inputStream.use { input ->
                partial.outputStream().use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        kotlin.coroutines.coroutineContext.ensureActive()
                        val read = input.read(buffer)
                        if (read < 0) break
                        output.write(buffer, 0, read)
                        digest.update(buffer, 0, read)
                        done += read
                        downloaded = (done.toFloat() / total).coerceIn(0f, 1f)
                    }
                }
            }
            val sum = digest.digest().joinToString("") { "%02x".format(it) }
            if (sum != offer.sha256) throw IOException(context.getString(R.string.download_not_the_file))
        } finally {
            connection.disconnect()
        }
    }

    /**
     * Read a soundfont's sounds; returns the one it starts with, or null (and says why). [name]
     * is the one it is kept under, when it is read before it takes it: the chosen soundfont,
     * copied in again, keeps its sound.
     */
    private suspend fun readPresets(font: File, name: String = font.name): String? {
        val about = state.guarded { JSONObject(Core.call("soundfont_about", font.absolutePath)) } ?: return null
        if (about.has("error")) {
            state.flash(context.getString(R.string.soundfont_unusable, about.getString("error")))
            return null
        }
        val rows = about.getJSONArray("presets")
        presets = (0 until rows.length()).map { rows.getJSONArray(it).let { row -> row.getString(0) to row.getString(1) } }
        return if (name == chosenName && presets.any { it.first == preset }) preset else about.getString("first")
    }

    private fun remember(name: String, key: String) {
        chosenName = name
        preset = key
        preferences.edit().putString(CHOSEN, name).putString(PRESET, key).apply()
    }

    private fun listed(): List<String> =
        folder.listFiles { file -> file.isFile && file.name.lowercase().endsWith(".sf2") }
            ?.map { it.name }?.sorted().orEmpty()

    private fun nameOf(uri: Uri): String? =
        context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { if (it.moveToFirst()) it.getString(0) else null }

    private fun parseOffers(json: String): List<SoundfontOffer> {
        val rows = JSONArray(json)
        return (0 until rows.length()).map {
            val row = rows.getJSONObject(it)
            SoundfontOffer(
                row.getString("key"), row.getString("name"), row.getInt("megabytes"),
                row.getString("licence"), row.getString("file"), row.getString("url"),
                row.getString("sha256"), row.getBoolean("playful"),
            )
        }
    }

    private companion object {
        const val CHOSEN = "soundfont"
        const val PRESET = "soundfont_preset"

        /** The ending of a soundfont still being downloaded or copied in. */
        const val PARTIAL = ".part"
    }
}
