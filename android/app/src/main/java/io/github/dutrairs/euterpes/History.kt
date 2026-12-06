package io.github.dutrairs.euterpes

/**
 * Undo and Redo over whole states: each step keeps what was there before a change, so Undo
 * puts it back and Redo goes forward again. The latest [limit] steps are kept.
 */
internal class History<T>(private val limit: Int) {
    private val undone = ArrayDeque<T>()
    private val redone = ArrayDeque<T>()

    val canUndo: Boolean get() = undone.isNotEmpty()
    val canRedo: Boolean get() = redone.isNotEmpty()

    /** A change is being made: [before] is what Undo puts back, and what Redo had is gone. */
    fun remember(before: T) {
        undone.addLast(before)
        if (undone.size > limit) undone.removeFirst()
        redone.clear()
    }

    /** What to go back to from [now], which Redo then gives back; null when nothing was done. */
    fun undo(now: T): T? = step(undone, redone, now)

    /** What to go forward to from [now], which Undo then gives back; null when nothing was undone. */
    fun redo(now: T): T? = step(redone, undone, now)

    /** Forget every step, as when another score is opened. */
    fun clear() {
        undone.clear()
        redone.clear()
    }

    private fun step(from: ArrayDeque<T>, to: ArrayDeque<T>, now: T): T? {
        val state = from.removeLastOrNull() ?: return null
        to.addLast(now)
        return state
    }
}
