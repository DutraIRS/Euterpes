package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import kotlinx.coroutines.delay
import java.io.File

/** This copy of the app came without the models that read music: said as it is, not as a fault. */
class NoScanModels(message: String) : Exception(message)

/**
 * homr's models, which read a photographed page, and RapidOCR's, which read its words. Google
 * Play installs them with the app, in an install-time asset pack (`android/models`), where they
 * are assets under `homr/`. Both open each as a file, so each reading copies them into the app's
 * own storage and removes them when it ends: kept, they were a second copy of some 205 MB.
 */
object ScanModels {
    private const val FOLDER = "homr"
    private val MODELS = listOf("segnet_", "encoder_", "decoder_", "staff_relations_", "staff_pieces_", "numbers_")

    /**
     * The models' names among the app's assets, homr's and any others (the words' readers), or
     * null where the app came without homr's.
     */
    private fun names(context: Context): List<String>? {
        val found = context.assets.list(FOLDER).orEmpty().filter { it.endsWith(".onnx") }
        if (MODELS.any { prefix -> found.count { it.startsWith(prefix) } != 1 }) return null
        return found.sorted()
    }

    /** Whether the app came with the models: an APK built without its asset pack has none. */
    fun shipped(context: Context): Boolean = names(context) != null

    private fun folder(context: Context) = File(context.noBackupFilesDir, FOLDER)

    /** Remove the copies a reading cut short, or an earlier version, left behind. */
    fun clear(context: Context) {
        folder(context).deleteRecursively()
    }

    /**
     * Run [read] with the models as files in a folder, there only while it runs. Call it on one
     * thread at a time ([Core.scan]'s), or one reading would remove another's.
     */
    fun <T> asFiles(context: Context, read: (File) -> T): T {
        val names = names(context) ?: throw NoScanModels(context.getString(R.string.scan_no_models))
        val folder = folder(context)
        clear(context)
        try {
            folder.mkdirs()
            for (name in names) {
                context.assets.open("$FOLDER/$name").use { input -> File(folder, name).outputStream().use(input::copyTo) }
            }
            return read(folder)
        } finally {
            clear(context)
        }
    }
}

/**
 * What a reading tells as it goes on: [told] how much is read, from 0 to 1, it answers whether to
 * go on. Python calls [reached] through Chaquopy, on the scanner's thread.
 */
class ScanFollower(private val told: (Float) -> Boolean) {
    fun reached(share: Double): Boolean = told(share.toFloat())
}

/**
 * Shown while pages are read (each a minute or a few) or a recording listened to. *Cancel* calls
 * it off; nothing of it is opened.
 */
@Composable
fun ScanningDialog(state: AppState) {
    if (!state.scanning) return
    val palette = colours
    val (title, wait) = when {
        state.hearingRecording -> R.string.listen_reading to R.string.listen_wait
        state.scanPages > 1 -> R.string.scan_reading to R.string.scan_wait_pages
        else -> R.string.scan_reading to R.string.scan_wait
    }
    AlertDialog(
        onDismissRequest = {},
        properties = DialogProperties(dismissOnBackPress = false, dismissOnClickOutside = false),
        containerColor = palette.surface,
        title = { Text(stringResource(title), color = palette.text) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.CenterVertically) {
                    CalmProgress(palette.accent)
                    Text(stringResource(wait), color = palette.textSecondary)
                }
                if (!state.hearingRecording) PagesRead(state.scanShare, state.scanPages)
            }
        },
        confirmButton = {
            TextButton(onClick = state::cancelScan) {
                Text(stringResource(R.string.cancel), color = palette.accent)
            }
        },
    )
}

/** How much of the [pages] is read, and which of several is being read. */
@Composable
private fun PagesRead(share: Float, pages: Int) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        LinearProgressIndicator(progress = { share }, Modifier.fillMaxWidth(), color = colours.accent)
        if (pages > 1) {
            val page = ((share * pages).toInt() + 1).coerceAtMost(pages)
            Text(stringResource(R.string.scan_page_of, page, pages), color = colours.textSecondary)
        }
    }
}

/**
 * A ring that turns by steps, four times a second. The usual one is drawn anew for every frame
 * of the screen, for minutes, and takes from the page being read the processors it needs.
 */
@Composable
private fun CalmProgress(color: Color) {
    var turn by remember { mutableFloatStateOf(0f) }
    LaunchedEffect(Unit) {
        while (true) {
            delay(250)
            turn = (turn + 30f) % 360f
        }
    }
    CircularProgressIndicator(progress = { 0.3f }, modifier = Modifier.rotate(turn), color = color)
}
