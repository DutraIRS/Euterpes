package io.github.dutrairs.euterpes

import android.graphics.Bitmap
import android.graphics.pdf.PdfRenderer
import android.os.ParcelFileDescriptor
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import java.io.File
import kotlin.math.min

/** The most pages drawn: a preview, not a reader, as on the desktop. */
const val PREVIEW_PAGES = 12

/** The widest a page is drawn, in pixels: sharp enough, and a dozen stay small in memory. */
private const val WIDEST = 1100

/**
 * The pages of a library piece, one under the other, at the column's width: its PDF when it has
 * one, else its score engraved by the core.
 */
@Composable
fun PiecePreview(state: AppState, piece: LibraryPiece, modifier: Modifier) {
    BoxWithConstraints(modifier, contentAlignment = Alignment.Center) {
        val width = with(LocalDensity.current) { min(maxWidth.roundToPx(), WIDEST) }.coerceAtLeast(200)
        // The state is cleared for another piece, so its pages go with it: no growth per piece.
        val pages by produceState<List<Bitmap>?>(null, piece.path, piece.pdf, width) {
            value = null
            if (piece.pdf.isEmpty()) {
                value = state.engravedPages(piece, width)
                return@produceState
            }
            var drawn = emptyList<Bitmap>()
            withContext(Dispatchers.IO) {
                // Each page shows as it is drawn, not once the last one is.
                pdfPages(File(piece.pdf), width, { isActive }) {
                    drawn = drawn + it
                    value = drawn
                }
            }
            value = drawn
        }
        val shown = pages
        if (shown.isNullOrEmpty()) {
            Text(
                stringResource(if (shown == null) R.string.engraving else R.string.no_preview),
                color = colours.textMuted,
                fontSize = 14.sp,
            )
            return@BoxWithConstraints
        }
        LazyColumn(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(shown) { page ->
                Box(Modifier.fillMaxWidth().padding(horizontal = 2.dp)) {
                    Image(
                        page.asImageBitmap(),
                        contentDescription = null,
                        Modifier.fillMaxWidth().aspectRatio(page.width.toFloat() / page.height),
                        contentScale = ContentScale.FillWidth,
                    )
                }
            }
        }
    }
}

/**
 * Gives [show] a PDF's first pages as pictures [width] pixels wide, one by one, while they are
 * still [wanted]; none for a file that cannot be read.
 */
private fun pdfPages(file: File, width: Int, wanted: () -> Boolean, show: (Bitmap) -> Unit) {
    try {
        ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY).use { descriptor ->
            PdfRenderer(descriptor).use { renderer ->
                for (number in 0 until min(renderer.pageCount, PREVIEW_PAGES)) {
                    if (!wanted()) break
                    renderer.openPage(number).use { page ->
                        val high = width * page.height / page.width
                        val drawn = Bitmap.createBitmap(width, high, Bitmap.Config.ARGB_8888)
                        drawn.eraseColor(android.graphics.Color.WHITE) // a PDF paints no paper
                        page.render(drawn, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                        show(drawn)
                    }
                }
            }
        }
    } catch (_: Exception) {
        // The pages already shown stay.
    }
}
