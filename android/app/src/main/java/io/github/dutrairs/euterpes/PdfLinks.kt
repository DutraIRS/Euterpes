package io.github.dutrairs.euterpes

/** A clickable area of a PDF page and the address it opens, in points from the bottom left. */
class PdfLink(val left: Float, val bottom: Float, val right: Float, val top: Float, val url: String)

/**
 * Adds links to a PDF Android's PdfDocument wrote, which has no way to make them: an
 * incremental update appended to the file (as PDF allows) holds one link annotation per area
 * and each linked page again with its annotations. The desktop's PDFs keep their links the
 * same way through Qt; here the score's "More about it" line opens its page again.
 */
object PdfLinks {
    /** The PDF with [links] (one list per page, in page order) added; unchanged without any. */
    fun add(pdf: ByteArray, links: List<List<PdfLink>>): ByteArray {
        if (links.all { it.isEmpty() }) return pdf
        val text = String(pdf, Charsets.ISO_8859_1) // one char per byte, so offsets are bytes
        val trailer = text.substring(text.lastIndexOf("trailer"))
        val size = number(trailer, "/Size") ?: return pdf
        val root = number(trailer, "/Root") ?: return pdf
        val previous = Regex("startxref\\s+(\\d+)").findAll(text).lastOrNull()?.groupValues?.get(1) ?: return pdf
        val pages = pages(text, root)
        val update = StringBuilder("\n")
        val offsets = sortedMapOf<Int, Int>()
        var next = size
        pages.zip(links).forEach { (page, areas) ->
            if (areas.isEmpty()) return@forEach
            val annotations = areas.map { link ->
                val number = next++
                offsets[number] = pdf.size + update.length
                update.append("$number 0 obj\n").append(annotation(link)).append("\nendobj\n")
                number
            }
            val dictionary = dictionary(text, page) ?: return pdf
            val end = dictionary.lastIndexOf(">>")
            val refs = annotations.joinToString(" ") { "$it 0 R" }
            offsets[page] = pdf.size + update.length
            update.append("$page 0 obj\n").append(dictionary.substring(0, end))
                .append("\n/Annots [$refs]>>\nendobj\n")
        }
        val table = pdf.size + update.length
        update.append("xref\n")
        for ((number, offset) in offsets) update.append("$number 1\n").append("%010d 00000 n \n".format(offset))
        val info = number(trailer, "/Info")?.let { " /Info $it 0 R" }.orEmpty()
        update.append("trailer\n<</Size $next /Root $root 0 R$info /Prev $previous>>\n")
        update.append("startxref\n$table\n%%EOF\n")
        return pdf + update.toString().toByteArray(Charsets.ISO_8859_1)
    }

    private fun annotation(link: PdfLink): String {
        val rect = listOf(link.left, link.bottom, link.right, link.top).joinToString(" ") { "%.2f".format(java.util.Locale.ROOT, it) }
        val address = link.url.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        return "<</Type /Annot /Subtype /Link /Rect [$rect] /Border [0 0 0] /A <</S /URI /URI ($address)>>>>"
    }

    /** The number of the object a key of a dictionary refers to, as in `/Root 20 0 R`. */
    private fun number(text: String, key: String): Int? =
        Regex(Regex.escape(key) + "\\s+(\\d+)").find(text)?.groupValues?.get(1)?.toInt()

    /** The text of a plain object's dictionary, from `<<` to its last `>>`. */
    private fun dictionary(text: String, number: Int): String? {
        val start = Regex("(?m)^$number 0 obj\\s*").findAll(text).lastOrNull() ?: return null
        val end = text.indexOf("endobj", start.range.last)
        return text.substring(start.range.last + 1, end).trimEnd()
    }

    /** The page objects in page order, through the catalogue's tree of pages. */
    private fun pages(text: String, root: Int): List<Int> {
        val tree = dictionary(text, root)?.let { number(it, "/Pages") } ?: return emptyList()
        val found = mutableListOf<Int>()
        fun walk(number: Int) {
            val node = dictionary(text, number) ?: return
            if (Regex("/Type\\s*/Pages\\b").containsMatchIn(node)) {
                val kids = Regex("/Kids\\s*\\[([^\\]]*)]").find(node)?.groupValues?.get(1).orEmpty()
                Regex("(\\d+)\\s+0\\s+R").findAll(kids).forEach { walk(it.groupValues[1].toInt()) }
            } else {
                found.add(number)
            }
        }
        walk(tree)
        return found
    }
}
