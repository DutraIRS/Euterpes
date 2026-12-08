package io.github.dutrairs.euterpes

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Handler
import android.os.Looper

/**
 * Euterpes as one of the phone's players: [claim] takes the audio as music starts, which pauses
 * another app's, and the app is told to pause its own when another takes it back (a call, an
 * alarm, another player) or when headphones are unplugged and the sound would move to the
 * speaker. A notification's sound only turns the music down, which Android does by itself.
 *
 * @param taken another app took the audio.
 * @param unplugged headphones, or another way of listening, were taken away.
 */
class AudioGuard(private val context: Context, taken: () -> Unit, unplugged: () -> Unit) {
    private val manager = context.getSystemService(AudioManager::class.java)
    private val request = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
        .setAudioAttributes(
            AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                .build(),
        )
        .setOnAudioFocusChangeListener(
            { change ->
                if (change == AudioManager.AUDIOFOCUS_LOSS || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) taken()
            },
            Handler(Looper.getMainLooper()),
        )
        .build()
    private val noisy = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            if (intent.action == AudioManager.ACTION_AUDIO_BECOMING_NOISY) unplugged()
        }
    }

    init {
        // A broadcast of Android's own, which needs no word on who else may send it.
        context.registerReceiver(noisy, IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY))
    }

    /** Music is about to sound. */
    fun claim() {
        manager.requestAudioFocus(request)
    }

    /** The app falls silent: the audio is another's. */
    fun letGo() {
        manager.abandonAudioFocusRequest(request)
    }

    fun close() {
        letGo()
        context.unregisterReceiver(noisy)
    }
}
