package io.github.dutrairs.euterpes

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.result.contract.ActivityResultContract
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.content.IntentCompat
import androidx.core.view.WindowCompat
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.snapshotFlow
import androidx.compose.runtime.withFrameNanos
import kotlinx.coroutines.flow.first
import androidx.lifecycle.lifecycleScope

/**
 * The one window of Euterpes on Android. It starts the Python core, then shows the same pages the
 * desktop has: a rail at the left, the page, and the bar of playback controls along the bottom.
 */
class MainActivity : ComponentActivity() {
    private lateinit var state: AppState

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        state = AppState(applicationContext, lifecycleScope)
        state.askMicrophone = ::askMicrophone
        state.createFile = ::createFile
        state.chooseFile = ::chooseFile
        state.chooseFolder = ::chooseFolder
        state.chooseFiles = ::chooseFiles
        state.takePicture = ::takePicture
        state.start()
        if (savedInstanceState == null) handOver(intent) // not again when Android restores the app
        setContent {
            EuterpesTheme(state.themeName, state.options.accent, state.options.textColour) {
                val dark = colours.dark
                LaunchedEffect(dark) {
                    // The clock and the signs beside it go by the app's theme, not by the system's.
                    WindowCompat.getInsetsController(window, window.decorView).apply {
                        isAppearanceLightStatusBars = !dark
                        isAppearanceLightNavigationBars = !dark
                    }
                }
                LaunchedEffect(Unit) {
                    while (true) {
                        // Asleep until something moves; then follow it every frame, and once more
                        // after it has stopped, so that what is shown settles where it ended.
                        snapshotFlow { state.moving }.first { it }
                        do {
                            withFrameNanos { state.tick() }
                        } while (state.moving || state.settling)
                    }
                }
                // The screen stays lit while anything sounds, listens or is practiced, while a
                // recording into notation goes on, and while a page is read, for minutes: a dark
                // screen sends the app to the background, which stops them all, and playing an
                // instrument touches no screen.
                val window = androidx.compose.ui.platform.LocalView.current
                val awake = state.moving || state.recorder.running || state.scanning
                androidx.compose.runtime.DisposableEffect(awake) {
                    window.keepScreenOn = awake
                    onDispose { window.keepScreenOn = false }
                }
                App(state)
            }
        }
    }

    private var answer: ((Boolean) -> Unit)? = null
    private val permission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        answer?.invoke(granted)
        answer = null
    }

    /** Ask Android for the microphone the first time the tuner listens; Android remembers. */
    private fun askMicrophone(granted: (Boolean) -> Unit) {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            granted(true)
            return
        }
        answer = granted
        permission.launch(Manifest.permission.RECORD_AUDIO)
    }

    private var created: ((Uri?) -> Unit)? = null
    private val creator = registerForActivityResult(CreateFile()) { uri ->
        created?.invoke(uri)
        created = null
    }

    /** Ask where to write an export with Android's file picker, a name and type suggested. */
    private fun createFile(name: String, mime: String, then: (Uri?) -> Unit) {
        created = then
        creator.launch(name to mime)
    }

    private var opened: ((Uri?) -> Unit)? = null
    private val chooser = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        opened?.invoke(uri)
        opened = null
    }

    /** Ask for a file to read with Android's file picker: any kind, the core says what it can. */
    private fun chooseFile(then: (Uri?) -> Unit) {
        opened = then
        chooser.launch(arrayOf("*/*"))
    }

    private var folder: ((Uri?) -> Unit)? = null
    private val folders = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        folder?.invoke(uri)
        folder = null
    }

    /** Ask for a folder to read, the picker opened where the file at [from] is, if it can. */
    private fun chooseFolder(from: Uri, then: (Uri?) -> Unit) {
        folder = then
        folders.launch(from)
    }

    private var several: ((List<Uri>) -> Unit)? = null
    private val multiple = registerForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        several?.invoke(uris)
        several = null
    }

    /** Ask for files to read, as many as are wanted. */
    private fun chooseFiles(then: (List<Uri>) -> Unit) {
        several = then
        multiple.launch(arrayOf("*/*"))
    }

    private var taken: ((Boolean) -> Unit)? = null
    private val camera = registerForActivityResult(ActivityResultContracts.TakePicture()) { done ->
        taken?.invoke(done)
        taken = null
    }

    /**
     * Ask the camera app for a picture, written into [file] through the app's file provider: the
     * app itself never opens the camera, so it needs no permission for it.
     */
    private fun takePicture(file: java.io.File, then: (Boolean) -> Unit) {
        taken = then
        val uri = androidx.core.content.FileProvider.getUriForFile(this, "$packageName.files", file)
        try {
            camera.launch(uri)
        } catch (_: android.content.ActivityNotFoundException) {
            taken = null
            state.flash(getString(R.string.scan_no_camera))
        }
    }

    /** The app is already open and another app opens a file with it, or shares one to it. */
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handOver(intent)
    }

    /** A file another app hands over (Open with, Share): opened as Import opens one. */
    private fun handOver(intent: Intent?) {
        if (intent == null) return
        val uri = when (intent.action) {
            Intent.ACTION_VIEW -> intent.data
            Intent.ACTION_SEND -> IntentCompat.getParcelableExtra(intent, Intent.EXTRA_STREAM, Uri::class.java)
            else -> null
        } ?: return
        state.openHandedOver(uri, intent.type)
    }

    override fun onStop() {
        super.onStop()
        state.pauseForBackground()
        state.keepDraft() // from here Android may close the app at any time
    }

    override fun onDestroy() {
        state.release()
        super.onDestroy()
    }
}

/** Android's "create a document" picker, told a suggested name and a type each time. */
private class CreateFile : ActivityResultContract<Pair<String, String>, Uri?>() {
    override fun createIntent(context: Context, input: Pair<String, String>): Intent =
        Intent(Intent.ACTION_CREATE_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE)
            .setType(input.second)
            .putExtra(Intent.EXTRA_TITLE, input.first)

    override fun parseResult(resultCode: Int, intent: Intent?): Uri? =
        if (resultCode == Activity.RESULT_OK) intent?.data else null
}
