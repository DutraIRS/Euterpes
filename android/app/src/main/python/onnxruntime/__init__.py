"""The part of ``onnxruntime`` homr and RapidOCR use, on ONNX Runtime's Android library (Java).

The desktop's ``onnxruntime`` has no Android build for Chaquopy's Python, so this module stands
in for it inside the app: sessions, IO binding and values, run on the CPU by the same ONNX
Runtime version the desktop runs (1.32), through Chaquopy's bridge to Java. A value an output
gives stays a Java tensor until ``numpy()`` asks for its numbers, so homr's decoder hands its
cache from one step to the next without copying it.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from java import jarray, jbyte, jclass, jlong

_OrtEnvironment = jclass("ai.onnxruntime.OrtEnvironment")
_OrtSession = jclass("ai.onnxruntime.OrtSession")
_OnnxTensor = jclass("ai.onnxruntime.OnnxTensor")
_OnnxJavaType = jclass("ai.onnxruntime.OnnxJavaType")
_ByteBuffer = jclass("java.nio.ByteBuffer")
_ByteOrder = jclass("java.nio.ByteOrder")
_HashMap = jclass("java.util.HashMap")
_LinkedHashSet = jclass("java.util.LinkedHashSet")

_TYPES = {
    np.dtype(np.float32): "FLOAT",
    np.dtype(np.float16): "FLOAT16",
    np.dtype(np.int64): "INT64",
    np.dtype(np.int32): "INT32",
    np.dtype(np.int8): "INT8",
    np.dtype(np.uint8): "UINT8",
    np.dtype(np.bool_): "BOOL",
}
_DTYPES = {name: dtype for dtype, name in _TYPES.items()}

_environment = None


def _env() -> Any:
    global _environment
    if _environment is None:
        _environment = _OrtEnvironment.getEnvironment()
        # The library's own usage reporting: its starter is left out of the manifest, and this
        # keeps it off should anything start it all the same. Euterpes sends nothing.
        _environment.setTelemetry(False)
    return _environment


def set_default_logger_severity(level: int) -> None:
    """Kept for homr: the Android library logs to logcat at its own level."""


def get_available_providers() -> list[str]:
    """Only the CPU: homr and RapidOCR then take their CPU paths."""
    return ["CPUExecutionProvider"]


def get_device() -> str:
    """The CPU, as the desktop's CPU build says."""
    return "CPU"


class GraphOptimizationLevel:
    """Kept for RapidOCR, which asks for every optimisation: the Android library's default."""

    ORT_DISABLE_ALL, ORT_ENABLE_BASIC, ORT_ENABLE_EXTENDED, ORT_ENABLE_ALL = 0, 1, 2, 99


def preload_dlls(*_args: Any, **_kwargs: Any) -> None:
    """Nothing to preload on Android."""


def _tensor(array: np.ndarray) -> Any:
    """A Java tensor holding a copy of a numpy array's numbers."""
    array = np.ascontiguousarray(array)
    kind = _TYPES.get(array.dtype)
    if kind is None:
        raise TypeError(f"onnxruntime on Android: no tensor of {array.dtype}")
    data = array.astype(array.dtype.newbyteorder("<"), copy=False).tobytes()
    buffer = _ByteBuffer.allocateDirect(len(data)).order(_ByteOrder.LITTLE_ENDIAN)
    buffer.put(jarray(jbyte)(data))
    buffer.rewind()
    shape = jarray(jlong)([int(size) for size in array.shape])
    return _OnnxTensor.createTensor(_env(), buffer, shape, getattr(_OnnxJavaType, kind))


def _array(tensor: Any) -> np.ndarray:
    """A Java tensor's numbers, as a numpy array of its shape."""
    info = tensor.getInfo()
    dtype = _DTYPES[str(info.type.name())]
    shape = tuple(int(size) for size in info.getShape())
    buffer = tensor.getByteBuffer()
    data = jarray(jbyte)(buffer.remaining())
    buffer.get(data)
    return np.frombuffer(bytes(data), dtype=dtype.newbyteorder("<")).astype(dtype).reshape(shape)


class OrtValue:
    """A value for a session: numbers from numpy, or a tensor an output gave."""

    def __init__(self, array: np.ndarray | None = None, tensor: Any = None) -> None:
        self._array, self._tensor = array, tensor

    @staticmethod
    def ortvalue_from_numpy(array: np.ndarray, *_device: Any) -> OrtValue:
        return OrtValue(array=np.ascontiguousarray(array))

    def numpy(self) -> np.ndarray:
        if self._array is None:
            self._array = _array(self._tensor)
        return self._array

    def _java(self, made: list[Any]) -> Any:
        """The Java tensor to run with; one made here is listed in ``made`` to close after.

        One made from numpy is made afresh for each run and not kept: it is closed after it.
        """
        if self._tensor is not None:
            return self._tensor
        made.append(_tensor(self._array))
        return made[-1]


class _Node:
    def __init__(self, name: str) -> None:
        self.name = name


class _ModelMetadata:
    """What a model says of itself: RapidOCR reads its recogniser's characters from here."""

    def __init__(self, custom: dict[str, str]) -> None:
        self.custom_metadata_map = custom


class SessionOptions:
    """Kept for callers that make one; the Android library's defaults are used."""


class IOBinding:
    """The inputs and outputs of the next run, named, as homr binds them."""

    def __init__(self) -> None:
        self._inputs: dict[str, OrtValue] = {}
        self._outputs: list[str] = []
        self._results: list[OrtValue] = []
        self._held: Any = None

    def __del__(self) -> None:
        """Free the last run's outputs, which the binding keeps for the next run."""
        held = getattr(self, "_held", None)
        if held is not None:
            held.close()

    def bind_cpu_input(self, name: str, array: np.ndarray) -> None:
        self._inputs[name] = OrtValue(array=np.ascontiguousarray(array))

    def bind_ortvalue_input(self, name: str, value: OrtValue) -> None:
        self._inputs[name] = value

    def bind_output(self, name: str, *_device: Any) -> None:
        if name not in self._outputs:
            self._outputs.append(name)

    def get_outputs(self) -> list[OrtValue]:
        return list(self._results)


class InferenceSession:
    """A model, loaded once, run on the CPU."""

    def __init__(self, path: str, sess_options: Any = None, providers: Any = None, **_: Any):
        options = _OrtSession.SessionOptions()
        # A thread that waits sleeps, as on the desktop (euterpes/omr_staves.py): staves are read
        # side by side, and a phone's battery is spared.
        options.addConfigEntry("session.intra_op.allow_spinning", "0")
        self._session = _env().createSession(str(path), options)
        self._input_names = [str(name) for name in self._session.getInputInfo().keySet().toArray()]
        self._output_names = [
            str(name) for name in self._session.getOutputInfo().keySet().toArray()
        ]

    def __del__(self) -> None:
        """Free the model's native memory as soon as homr lets go of it, not at Java's leisure."""
        session = getattr(self, "_session", None)
        if session is not None:
            session.close()

    def get_providers(self) -> list[str]:
        return get_available_providers()

    def get_modelmeta(self) -> _ModelMetadata:
        custom = self._session.getMetadata().getCustomMetadata()
        return _ModelMetadata({str(key): str(custom.get(key)) for key in custom.keySet().toArray()})

    def get_inputs(self) -> list[_Node]:
        return [_Node(name) for name in self._input_names]

    def get_outputs(self) -> list[_Node]:
        return [_Node(name) for name in self._output_names]

    def io_binding(self) -> IOBinding:
        return IOBinding()

    def _run(self, inputs: dict[str, OrtValue], outputs: list[str]) -> tuple[Any, list[OrtValue]]:
        made: list[Any] = []
        feed = _HashMap()
        for name, value in inputs.items():
            feed.put(name, value._java(made))
        wanted = _LinkedHashSet()
        for name in outputs:
            wanted.add(name)
        try:
            result = self._session.run(feed, wanted)
        finally:
            for tensor in made:  # what was made for this run only
                tensor.close()
        values = [OrtValue(tensor=result.get(name).get()) for name in outputs]
        return result, values

    def run_with_iobinding(self, iobinding: IOBinding, *_args: Any) -> None:
        names = iobinding._outputs or self._output_names
        result, iobinding._results = self._run(iobinding._inputs, names)
        if iobinding._held is not None:
            # The last run's outputs were this run's inputs (the decoder's cache): free them now.
            iobinding._held.close()
        iobinding._held = result
        iobinding._inputs = {}

    def run(self, output_names: list[str] | None, input_feed: dict[str, Any], *_: Any) -> list:
        inputs = {
            name: value if isinstance(value, OrtValue) else OrtValue(array=np.asarray(value))
            for name, value in input_feed.items()
        }
        result, values = self._run(inputs, list(output_names or self._output_names))
        try:
            return [value.numpy() for value in values]
        finally:
            result.close()
