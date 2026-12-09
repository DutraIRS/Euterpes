package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import kotlin.math.PI
import kotlin.math.sin

/** The Kotlin YIN tracker finds what the desktop's (euterpes/dsp/pitch.py) finds. */
class YinTrackerTest {
    private val tracker = YinTracker()

    private fun tone(hertz: Double, vararg overtones: Double): FloatArray = FloatArray(YinTracker.FRAME) { i ->
        val time = i.toDouble() / SAMPLE_RATE
        var value = 0.3 * sin(2 * PI * hertz * time)
        overtones.forEachIndexed { n, gain -> value += gain * sin(2 * PI * hertz * (n + 2) * time) }
        value.toFloat()
    }

    @Test
    fun aPureToneIsFoundWithinACent() {
        for (hertz in listOf(82.41, 110.0, 196.0, 440.0, 1046.5)) {
            val found = tracker.analyse(tone(hertz)).first!!
            assertEquals(0.0, (midiOf(found, 440.0) - midiOf(hertz, 440.0)) * 100, 1.0)
        }
    }

    @Test
    fun theEndsOfTheRangeAreFoundWithinTheDesktopsSixCents() {
        // A double bass's low E and a piano's top C, as the desktop's tuner reaches them.
        for (hertz in listOf(41.2, 55.0, 2093.0, 4186.0)) {
            val found = tracker.analyse(tone(hertz)).first!!
            assertEquals(0.0, (midiOf(found, 440.0) - midiOf(hertz, 440.0)) * 100, 6.0)
        }
    }

    @Test
    fun loudOvertonesDoNotFoolIt() {
        // A string's second and third harmonics louder than its fundamental.
        val found = tracker.analyse(tone(110.0, 0.5, 0.4)).first!!
        assertEquals(110.0, found, 0.5)
    }

    @Test
    fun aTrackerUsedBeforeHearsAsAFreshOneDoes() {
        // The curve is made only as far as the first dip, over what the frame before left.
        for (hertz in listOf(41.2, 4186.0, 440.0, 82.41, 1046.5)) {
            val fresh = YinTracker().analyse(tone(hertz)).first!!
            assertEquals(fresh, tracker.analyse(tone(hertz)).first!!, 0.0)
        }
    }

    @Test
    fun silenceHasNoPitch() {
        assertNull(tracker.analyse(FloatArray(YinTracker.FRAME)).first)
        assertNull(tracker.analyse(tone(440.0).map { it * 0.001f }.toFloatArray()).first)
    }

    @Test
    fun readingsNameTheNearestNoteOrMeasureAgainstTheChosenOne() {
        val sharp = readingOf(446.0, 440.0)
        assertEquals("A", sharp.name)
        assertEquals(4, sharp.octave)
        assertEquals(23.4, sharp.cents, 0.1)
        assertEquals("F♯", readingOf(370.0, 440.0).name)
        // A string a whole tone low reads -200 against its note, not folded into ±50.
        assertEquals(-200.0, readingAgainst(392.0, 69, 440.0).cents, 0.5)
    }
}
