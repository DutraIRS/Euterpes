package io.github.dutrairs.euterpes

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/**
 * homr's models, which read a photographed page, and RapidOCR's, which read its words. Google
 * Play installs them with the app, in an install-time asset pack (`android/models`), where they
 * are assets under `homr/`. Both open each as a file, so the first scan copies them into the
 * app's own storage; an update of the app copies them again.
 */
object ScanModels {
    private const val FOLDER = "homr"
    private val MODELS = listOf("segnet_", "encoder_", "decoder_")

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

    /** The folder of the models as files, copied from the assets the first time. */
    suspend fun folder(context: Context): File = withContext(Dispatchers.IO) {
        val names = names(context) ?: error(context.getString(R.string.scan_no_models))
        val folder = File(context.noBackupFilesDir, FOLDER)
        val stamp = File(folder, "copied")
        val version = context.packageManager.getPackageInfo(context.packageName, 0).longVersionCode
        val wanted = "$version ${names.joinToString(" ")}"
        if (stamp.isFile && stamp.readText() == wanted) return@withContext folder
        folder.deleteRecursively()
        folder.mkdirs()
        for (name in names) {
            val part = File(folder, "$name.part")
            context.assets.open("$FOLDER/$name").use { input -> part.outputStream().use(input::copyTo) }
            check(part.renameTo(File(folder, name))) { "$name was not copied" }
        }
        stamp.writeText(wanted)
        folder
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
                CircularProgressIndicator(color = palette.accent)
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
