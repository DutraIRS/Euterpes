package io.github.dutrairs.euterpes

import ai.onnxruntime.OnnxJavaType
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * What goes into a model and what came out of it last, for the app's Python `onnxruntime`.
 *
 * homr spells a staff's notes one small step at a time, each step with some forty numbers and
 * tables in and as many out, most of them the last step's results handed on. Every call from
 * Python to Java costs, so a step is one call here, and what is handed on stays on this side.
 * One thread at a time uses a run; several runs may share a session.
 */
class ModelRun(private val session: OrtSession) : AutoCloseable {
    /** A table written by Python, in memory the model reads where it is. */
    private class Given(val tensor: OnnxTensor, val place: ByteBuffer, val shape: LongArray)

    private val environment = OrtEnvironment.getEnvironment()
    private val given = HashMap<String, Given>()
    private var handedOn = emptyArray<String>()
    private var from = IntArray(0)
    private var wanted: Set<String> = session.outputNames
    private var last: OrtSession.Result? = null

    /** The outputs to work out, in the order [numbers] and [shape] count them. */
    fun want(names: Array<String>) {
        wanted = LinkedHashSet(names.asList())
    }

    /** Sets an input to these numbers (little-endian), in the place of its last if it fits. */
    fun give(name: String, numbers: ByteArray, shape: LongArray, type: OnnxJavaType) {
        val old = given[name]
        if (old != null && old.shape.contentEquals(shape) && old.place.capacity() == numbers.size) {
            old.place.rewind()
            old.place.put(numbers)
            return
        }
        val place = ByteBuffer.allocateDirect(numbers.size).order(ByteOrder.LITTLE_ENDIAN)
        place.put(numbers).rewind()
        given[name] = Given(OnnxTensor.createTensor(environment, place, shape, type), place, shape)
        old?.tensor?.close()
    }

    /** From now on, hands each of these inputs the last run's output of that number. */
    fun handOn(names: Array<String>, outputs: IntArray) {
        names.forEach { given.remove(it)?.tensor?.close() }
        handedOn = names
        from = outputs
    }

    /** Runs the model; the run before's outputs are let go of. */
    fun run() {
        val feed = HashMap<String, OnnxTensor>(2 * (given.size + handedOn.size))
        given.forEach { (name, input) -> feed[name] = input.tensor }
        handedOn.forEachIndexed { index, name -> feed[name] = output(from[index]) }
        val result = session.run(feed, wanted)
        last?.close()
        last = result
    }

    /** The numbers of an output of the last run, little-endian. */
    fun numbers(index: Int): ByteArray {
        val buffer = output(index).byteBuffer
        return ByteArray(buffer.remaining()).also { buffer.get(it) }
    }

    /** The shape of an output of the last run. */
    fun shape(index: Int): LongArray = output(index).info.shape

    private fun output(index: Int): OnnxTensor =
        checkNotNull(last) { "the model has not run" }.get(index) as OnnxTensor

    override fun close() {
        last?.close()
        last = null
        given.values.forEach { it.tensor.close() }
        given.clear()
    }
}
