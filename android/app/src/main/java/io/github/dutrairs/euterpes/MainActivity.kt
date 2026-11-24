package io.github.dutrairs.euterpes

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.withFrameNanos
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
        state.start()
        setContent {
            EuterpesTheme(state.themeName) {
                LaunchedEffect(Unit) {
                    while (true) withFrameNanos { state.tick() } // follow playback every frame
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

    override fun onStop() {
        super.onStop()
        state.pauseForBackground()
    }

    override fun onDestroy() {
        state.release()
        super.onDestroy()
    }
}
