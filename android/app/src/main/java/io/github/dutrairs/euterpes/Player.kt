package io.github.dutrairs.euterpes

import android.media.MediaPlayer
import java.io.File

/**
 * Plays the score: the core writes it as a MIDI file and Android's built-in General MIDI
 * synthesiser sounds it. Times are seconds of the file, at the tempo it was written at.
 */
class Player {
    // Load and prepare happen off the main thread. The lock protects every access to the native
    // object; generation makes an old prepare unable to resurrect a player released meanwhile.
    private val lock = Any()
    private var generation = 0L
    private var media: MediaPlayer? = null

    /**
     * Get ready to play a MIDI file from its start; nothing sounds until [play].
     *
     * Returns false when a later [load] or [release] superseded this preparation. Preparation
     * errors are released and thrown: they are genuine player failures, not another thread's
     * normal replacement.
     */
    fun load(midi: File): Boolean {
        val mine = synchronized(lock) { ++generation }
        val made = MediaPlayer()
        try {
            made.setDataSource(midi.absolutePath)
            made.prepare()
        } catch (error: Exception) {
            made.release()
            throw error
        }
        val old = synchronized(lock) {
            if (generation != mine) {
                made.release()
                return false
            }
            made.setOnCompletionListener { completed ->
                synchronized(lock) {
                    if (media === completed) finished = true
                }
            }
            finished = false
            media.also {
                media = made
            }
        }
        old?.release()
        applyVolume()
        return true
    }

    /** Whether playback reached the end since it last started. */
    var finished = false
        private set
        get() = synchronized(lock) { field }

    val loaded: Boolean get() = synchronized(lock) { media != null }

    val playing: Boolean get() = read(false) { it.isPlaying }

    /** Where playback is, in seconds of the file. */
    val seconds: Float get() = read(0) { it.currentPosition } / 1000f

    private fun <T> read(idle: T, read: (MediaPlayer) -> T): T =
        synchronized(lock) { media?.let(read) ?: idle }

    fun play() {
        synchronized(lock) {
            val player = media ?: return
            if (finished) {
                player.seekTo(0)
                finished = false
            }
            player.start()
        }
    }

    fun pause() {
        synchronized(lock) {
            media?.takeIf { it.isPlaying }?.pause()
        }
    }

    /** Stop and go back to the start. */
    fun stop() {
        synchronized(lock) {
            val player = media ?: return
            if (player.isPlaying) player.pause()
            player.seekTo(0)
            finished = false
        }
    }

    fun seek(seconds: Float) {
        synchronized(lock) {
            val player = media ?: return
            player.seekTo((seconds * 1000).toInt())
            finished = false
        }
    }

    /** Silence or restore the music, with the speaker button. */
    fun applyVolume() {
        val level = if (SoundStream.muted) 0f else 1f
        synchronized(lock) {
            media?.setVolume(level, level)
        }
    }

    fun release() {
        val old = synchronized(lock) {
            generation++
            finished = false
            media.also { media = null }
        }
        old?.release()
    }
}
