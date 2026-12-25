package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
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
 * Shown while a page is read (a minute or a few) or a recording listened to. *Cancel* lets the
 * reading finish unseen; nothing of it is opened.
 */
@Composable
fun ScanningDialog(state: AppState) {
    if (!state.scanning) return
    val palette = colours
    val (title, wait) = if (state.hearingRecording) {
        R.string.listen_reading to R.string.listen_wait
    } else {
        R.string.scan_reading to R.string.scan_wait
    }
    AlertDialog(
        onDismissRequest = {},
        properties = DialogProperties(dismissOnBackPress = false, dismissOnClickOutside = false),
        containerColor = palette.surface,
        title = { Text(stringResource(title), color = palette.text) },
        text = {
            Row(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalAlignment = Alignment.CenterVertically) {
                CalmProgress(palette.accent)
                Text(stringResource(wait), color = palette.textSecondary)
            }
        },
        confirmButton = {
            TextButton(onClick = state::cancelScan) {
                Text(stringResource(R.string.cancel), color = palette.accent)
            }
        },
    )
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
