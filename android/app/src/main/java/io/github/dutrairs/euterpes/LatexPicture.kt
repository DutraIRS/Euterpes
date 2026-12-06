package io.github.dutrairs.euterpes

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.util.Base64
import android.view.View
import android.webkit.WebView
import android.webkit.WebViewClient
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import org.json.JSONArray
import java.io.ByteArrayOutputStream
import kotlin.coroutines.resume
import kotlin.math.ceil
import kotlin.math.roundToInt

/**
 * A LaTeX block drawn as the desktop draws it, with no TeX: the core writes it as a page, its
 * formulas in MathML (`latex_page`), and a web view off the screen draws that page. The picture
 * is cropped to its ink and kept as the desktop keeps its own, black on clear at 20 px to the
 * em, so the block is the same size on either.
 */
object LatexPicture {
    /** Wider and higher than the article class's line and a block of it. */
    private const val PAGE_WIDTH = 760
    private const val PAGE_HEIGHT = 2400

    /** The page's size in CSS pixels, and whether the web view can draw MathML at all. */
    private const val MEASURE = """(function () {
        var box = document.body.getBoundingClientRect();
        return [Math.ceil(box.width), Math.ceil(box.height), typeof MathMLElement !== "undefined"];
    })()"""

    /** Why a block could not be drawn: the words for the player. */
    class Refused(message: String) : Exception(message)

    /**
     * Draw [page] and return its picture as base64 PNG.
     *
     * @throws Refused if this phone's web view cannot draw MathML, or the page has no ink.
     */
    suspend fun draw(context: Context, page: String): String {
        val bitmap = withTimeout(20_000) { withContext(Dispatchers.Main) { render(context, page) } }
        return withContext(Dispatchers.Default) { encode(bitmap) }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private suspend fun render(context: Context, page: String): Bitmap = suspendCancellableCoroutine { done ->
        val web = WebView(context)
        done.invokeOnCancellation { web.destroy() }
        web.settings.apply {
            javaScriptEnabled = true // only to measure the page, which holds no script
            blockNetworkLoads = true
            allowFileAccess = false
            allowContentAccess = false
        }
        web.setBackgroundColor(Color.TRANSPARENT)
        web.setLayerType(View.LAYER_TYPE_SOFTWARE, null)
        val density = context.resources.displayMetrics.density
        val width = (PAGE_WIDTH * density).roundToInt()
        val height = (PAGE_HEIGHT * density).roundToInt()
        web.measure(
            View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(height, View.MeasureSpec.EXACTLY),
        )
        web.layout(0, 0, width, height)
        web.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView, url: String?) {
                view.evaluateJavascript(MEASURE) { result ->
                    val size = JSONArray(result)
                    if (!size.getBoolean(2)) {
                        web.destroy()
                        if (done.isActive) done.resumeWith(Result.failure(Refused(context.getString(R.string.latex_no_mathml))))
                        return@evaluateJavascript
                    }
                    val cssWidth = size.getInt(0).coerceIn(1, PAGE_WIDTH)
                    val cssHeight = size.getInt(1).coerceIn(1, PAGE_HEIGHT)
                    // Drawn once the page is on the view's surface, not merely loaded.
                    view.postVisualStateCallback(0, object : WebView.VisualStateCallback() {
                        override fun onComplete(requestId: Long) {
                            val shot = Bitmap.createBitmap(
                                ceil(cssWidth * density).toInt(),
                                ceil(cssHeight * density).toInt(),
                                Bitmap.Config.ARGB_8888,
                            )
                            view.draw(Canvas(shot))
                            web.destroy()
                            // At 20 px to the em, as the desktop's TeX page read at 144 dpi.
                            val sized = Bitmap.createScaledBitmap(shot, cssWidth, cssHeight, true)
                            if (sized !== shot) shot.recycle()
                            if (done.isActive) done.resume(sized)
                        }
                    })
                }
            }
        }
        web.loadDataWithBaseURL(null, page, "text/html", "utf-8", null)
    }

    /** Crop the picture to its ink, make the ink black, and write it as base64 PNG. */
    private fun encode(picture: Bitmap): String {
        val width = picture.width
        val height = picture.height
        val pixels = IntArray(width * height)
        picture.getPixels(pixels, 0, width, 0, 0, width, height)
        picture.recycle()
        var left = width
        var top = height
        var right = -1
        var bottom = -1
        for (y in 0 until height) {
            for (x in 0 until width) {
                val alpha = pixels[y * width + x] ushr 24
                if (alpha != 0) {
                    if (x < left) left = x
                    if (x > right) right = x
                    if (y < top) top = y
                    if (y > bottom) bottom = y
                }
            }
        }
        if (right < 0) throw Refused("")
        val cropWidth = right - left + 1
        val cropHeight = bottom - top + 1
        val ink = IntArray(cropWidth * cropHeight)
        for (y in 0 until cropHeight) {
            for (x in 0 until cropWidth) {
                // The desktop keeps only how dark each point is; its colour comes from the pen.
                ink[y * cropWidth + x] = pixels[(top + y) * width + left + x] and 0xFF000000.toInt()
            }
        }
        val cropped = Bitmap.createBitmap(ink, cropWidth, cropHeight, Bitmap.Config.ARGB_8888)
        val bytes = ByteArrayOutputStream()
        cropped.compress(Bitmap.CompressFormat.PNG, 100, bytes)
        cropped.recycle()
        return Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP)
    }
}
