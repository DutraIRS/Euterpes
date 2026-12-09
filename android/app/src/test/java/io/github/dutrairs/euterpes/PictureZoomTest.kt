package io.github.dutrairs.euterpes

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** How large the whole score is drawn as one PNG or JPEG. */
class PictureZoomTest {
    @Test
    fun aShortPieceIsDrawnAtTwentyPixelsAStaffSpace() {
        assertEquals(20f, pictureZoom(120f, 200f), 0f)
        assertEquals(20f, pictureZoom(120f, 200f, JPEG_SIDE), 0f)
    }

    @Test
    fun onlyAPictureLessThanHalfAsFineIsCalledSmall() {
        assertFalse(pictureIsSmall(120f, 200f))
        assertFalse(pictureIsSmall(120f, 2_800f)) // some ten pages: about 11 pixels a staff space
        assertTrue(pictureIsSmall(120f, 18_000f))
        assertTrue(pictureIsSmall(120f, 18_000f, JPEG_SIDE))
    }

    @Test
    fun aVeryLongPieceStaysWithinWhatAJpegHolds() {
        // The shipped half-hour concerto's shape: 516 x 77492 pixels by the number of pixels alone.
        val width = 120f
        val height = 18_000f
        assertTrue(height * pictureZoom(width, height) > JPEG_SIDE)
        val zoom = pictureZoom(width, height, JPEG_SIDE)
        assertTrue((height * zoom).toInt() <= JPEG_SIDE.toInt())
        assertEquals(JPEG_SIDE, height * zoom, 1f)
    }
}
