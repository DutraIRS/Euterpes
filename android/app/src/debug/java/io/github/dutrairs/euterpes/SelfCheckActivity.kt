package io.github.dutrairs.euterpes

import android.app.Activity
import android.os.Bundle
import android.util.Log
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlin.concurrent.thread

/**
 * Debug builds only: runs the Python self-check (`euterpes_selfcheck.py`) on the files pushed
 * into the app's folder, and writes its report to logcat, under the tag EuterpesCheck. Started
 * with `adb shell am start -n io.github.dutrairs.euterpes/.SelfCheckActivity`.
 */
class SelfCheckActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        thread(name = "self-check") {
            val report = try {
                if (!Python.isStarted()) Python.start(AndroidPlatform(applicationContext))
                Python.getInstance().getModule("euterpes_selfcheck")
                    .callAttr("main", filesDir.absolutePath).toString()
            } catch (error: Throwable) {
                "self-check failed: $error"
            }
            report.lines().forEach { Log.i(TAG, it) }
            Log.i(TAG, "self-check done")
            runOnUiThread { finish() }
        }
    }

    private companion object {
        const val TAG = "EuterpesCheck"
    }
}
