package io.github.dutrairs.euterpes

import android.content.Context
import android.content.pm.PackageManager
import android.media.midi.MidiDevice
import android.media.midi.MidiDeviceInfo
import android.media.midi.MidiManager
import android.media.midi.MidiOutputPort
import android.media.midi.MidiReceiver
import android.os.Handler
import android.os.Looper
import android.os.SystemClock

/** The pitch the sustain pedal has among the notes, as in the core (euterpes/services/practice.py). */
const val PEDAL = -1

/** The controller number of the sustain pedal, and the value from which it counts as pressed. */
private const val SUSTAIN = 64
private const val SUSTAIN_DOWN = 64

/**
 * The notes in a stretch of MIDI bytes: pitch and velocity, 0 for a release, which a note-on of
 * velocity 0 is too. The sustain pedal is [PEDAL] with 1 for down and 0 for up. Running status is
 * followed; every other message is passed over. [status] is the status in force before the bytes;
 * the one in force after them is returned with the notes.
 */
fun midiNotes(bytes: ByteArray, offset: Int, count: Int, status: Int): Pair<List<Pair<Int, Int>>, Int> {
    val notes = mutableListOf<Pair<Int, Int>>()
    var running = status
    val data = IntArray(2)
    var held = 0
    for (i in offset until offset + count) {
        val byte = bytes[i].toInt() and 0xFF
        if (byte >= 0xF8) continue // a clock or the like, which may come between any two bytes
        if (byte >= 0x80) {
            running = if (byte < 0xF0) byte else 0 // a system message ends the running status
            held = 0
            continue
        }
        val kind = running and 0xF0
        if (kind == 0) continue
        data[held++] = byte
        val length = if (kind == 0xC0 || kind == 0xD0) 1 else 2
        if (held < length) continue
        held = 0
        if (kind == 0x90) notes += data[0] to data[1]
        if (kind == 0x80) notes += data[0] to 0
        if (kind == 0xB0 && data[0] == SUSTAIN) notes += PEDAL to (if (data[1] >= SUSTAIN_DOWN) 1 else 0)
    }
    return notes to running
}

/**
 * MIDI keyboards, by USB or Bluetooth, as Android finds them. One is open at a time, while the
 * Practice page wants it; its notes arrive on the main thread with the moment they were played.
 */
class MidiKeys(context: Context) {
    private val manager = if (context.packageManager.hasSystemFeature(PackageManager.FEATURE_MIDI)) {
        context.getSystemService(Context.MIDI_SERVICE) as? MidiManager
    } else {
        null
    }
    private val main = Handler(Looper.getMainLooper())
    private var device: MidiDevice? = null
    private var port: MidiOutputPort? = null
    private var wanted = ""

    /** Counts openings and closings: only the last opening asked for takes the keyboard. */
    private var turn = 0
    private var opening = false

    /** The keyboards connected now that send notes, by name. */
    fun names(): List<String> = sources().map(::nameOf)

    @Suppress("DEPRECATION") // the replacement needs Android 13
    private fun sources(): List<MidiDeviceInfo> =
        manager?.devices?.filter { it.outputPortCount > 0 }.orEmpty()

    private fun nameOf(info: MidiDeviceInfo): String =
        info.properties.getString(MidiDeviceInfo.PROPERTY_NAME)
            ?: info.properties.getString(MidiDeviceInfo.PROPERTY_PRODUCT)
            ?: "MIDI ${info.id}"

    /**
     * Open the keyboard of this name and give its notes to [note] (pitch, velocity, and when, on
     * the clock of [SystemClock.elapsedRealtimeNanos]); [pedal] is told as its sustain pedal goes
     * down or up, once each way, and [failed] when it cannot be opened.
     */
    fun open(
        name: String,
        note: (Int, Int, Long) -> Unit,
        pedal: (Boolean, Long) -> Unit = { _, _ -> },
        failed: () -> Unit,
    ) {
        // Asked again while it still opens, a second receiver would give every note twice.
        if (name == wanted && (port != null || opening)) return
        close()
        wanted = name
        val info = sources().firstOrNull { nameOf(it) == name }
        if (manager == null || info == null) {
            failed()
            return
        }
        val mine = turn
        opening = true
        manager.openDevice(info, { opened ->
            if (mine != turn) { // closed or changed while opening
                opened?.close()
                return@openDevice
            }
            opening = false
            val out = opened?.openOutputPort(0)
            if (out == null) {
                opened?.close()
                failed()
                return@openDevice
            }
            device = opened
            port = out
            out.connect(object : MidiReceiver() {
                private var status = 0
                private var pressed = 0 // a pedal that sends every depth in between is told no more
                override fun onSend(msg: ByteArray, offset: Int, count: Int, timestamp: Long) {
                    val at = SystemClock.elapsedRealtimeNanos()
                    val (notes, after) = midiNotes(msg, offset, count, status)
                    status = after
                    for ((pitch, velocity) in notes) {
                        if (pitch != PEDAL) {
                            main.post { if (wanted == name) note(pitch, velocity, at) }
                        } else if (velocity != pressed) {
                            pressed = velocity
                            main.post { if (wanted == name) pedal(velocity > 0, at) }
                        }
                    }
                }
            })
        }, main)
    }

    fun close() {
        turn++
        opening = false
        wanted = ""
        runCatching { port?.close() }
        runCatching { device?.close() }
        port = null
        device = null
    }
}
