package io.github.dutrairs.euterpes

import android.media.MediaPlayer
import java.io.File

/**
 * Plays the score: the core writes it as a MIDI file and Android's built-in General MIDI
 * synthesiser sounds it. Times are seconds of the file, at the tempo it was written at.
 */
class Player {
    private var media: MediaPlayer? = null
    private var file: File? = null

    /** Get ready to play a MIDI file from its start; nothing sounds until [play]. */
    fun load(midi: File) {
        release()
        file = midi
        media = MediaPlayer().apply {
            setDataSource(midi.absolutePath)
            prepare()
            setOnCompletionListener { finished = true }
        }
        finished = false
        applyVolume()
    }

    /** Whether playback reached the end since it last started. */
    @Volatile var finished = false
        private set

    val loaded: Boolean get() = media != null

    val playing: Boolean get() = media?.isPlaying == true

    /** Where playback is, in seconds of the file. */
    val seconds: Float get() = (media?.currentPosition ?: 0) / 1000f

    fun play() {
        val player = media ?: return
        if (finished) {
            player.seekTo(0)
            finished = false
        }
        player.start()
    }

    fun pause() {
        media?.takeIf { it.isPlaying }?.pause()
    }

    /** Stop and go back to the start. */
    fun stop() {
        val player = media ?: return
        if (player.isPlaying) player.pause()
        player.seekTo(0)
        finished = false
    }

    fun seek(seconds: Float) {
        media?.seekTo((seconds * 1000).toInt())
    }

    /** Silence or restore the music, with the speaker button. */
    fun applyVolume() {
        val level = if (SoundStream.muted) 0f else 1f
        media?.setVolume(level, level)
    }

    fun release() {
        media?.release()
        media = null
    }
}
