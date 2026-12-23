"""The part of ``onnxruntime`` homr and RapidOCR use, on ONNX Runtime's Android library (Java).

The desktop's ``onnxruntime`` has no Android build for Chaquopy's Python, so this module stands
in for it inside the app: sessions, IO binding and values, run on the CPU by the same ONNX
Runtime version the desktop runs (1.32), through Chaquopy's bridge to Java. A model is run by the
app's ``ModelRun``, one call from Python a run: homr's decoder takes a thousand small steps a page,
each with some forty values in and out. A value an output gives stays there until ``numpy()``
asks for its numbers, so the decoder hands its cache from one step to the next without copying it.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from java import jarray, jbyte, jclass, jint, jlong
from java.lang import String

_ModelRun = jclass("io.github.dutrairs.euterpes.ModelRun")
_OrtEnvironment = jclass("ai.onnxruntime.OrtEnvironment")
_OrtSession = jclass("ai.onnxruntime.OrtSession")
_OnnxJavaType = jclass("ai.onnxruntime.OnnxJavaType")
_Bytes, _Ints, _Longs, _Strings = (jarray(kind) for kind in (jbyte, jint, jlong, String))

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


class OrtValue:
    """A value for a model: numbers from numpy, or what an output of a run gave."""

    def __init__(
        self, array: np.ndarray | None = None, run: IOBinding | None = None, index: int = 0
    ) -> None:
        self._array, self._run, self._index = array, run, index
        self._turn = 0 if run is None else run._turn

    @staticmethod
    def ortvalue_from_numpy(array: np.ndarray, *_device: Any) -> OrtValue:
        return OrtValue(np.ascontiguousarray(array))

    def numpy(self) -> np.ndarray:
        """Its numbers: of an output, until its binding's next run."""
        if self._array is None:
            assert self._run is not None
            assert self._turn == self._run._turn, "the model has run again since"
            self._array = self._run._numbers(self._index)
        return self._array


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

    def __init__(self, session: InferenceSession) -> None:
        self._session = session
        self._run = _ModelRun(session._session)
        self._arrays: dict[str, np.ndarray] = {}
        self._handed: dict[str, int] = {}
        self._outputs: list[str] = []
        self._shapes: dict[tuple[int, ...], Any] = {}
        self._told: tuple[tuple[str, ...], dict[str, int]] = (), {}
        self._turn = 0

    def __del__(self) -> None:
        """Free what the last run took and gave, kept for the next one."""
        run = getattr(self, "_run", None)
        if run is not None:
            run.close()

    def bind_cpu_input(self, name: str, array: np.ndarray) -> None:
        self._arrays[name] = np.ascontiguousarray(array)

    def bind_ortvalue_input(self, name: str, value: OrtValue) -> None:
        if value._run is self and value._turn == self._turn and value._array is None:
            self._handed[name] = value._index
        else:
            self._arrays[name] = value.numpy()

    def bind_output(self, name: str, *_device: Any) -> None:
        if name not in self._outputs:
            self._outputs.append(name)

    def get_outputs(self) -> list[OrtValue]:
        return [OrtValue(run=self, index=index) for index in range(len(self._told[0]))]

    def _go(self) -> None:
        """Run the model on what was bound since the last run."""
        names = tuple(self._outputs or self._session._output_names)
        told, handed = self._told
        if names != told:
            self._run.want(_Strings(names))
        if self._handed != handed:
            self._run.handOn(_Strings(list(self._handed)), _Ints(list(self._handed.values())))
        self._told = names, self._handed
        for name, array in self._arrays.items():
            kind = _TYPES.get(array.dtype)
            if kind is None:
                raise TypeError(f"onnxruntime on Android: no tensor of {array.dtype}")
            shape = self._shapes.get(array.shape)
            if shape is None:
                shape = self._shapes[array.shape] = _Longs(list(array.shape))
            self._run.give(name, _bytes(array), shape, getattr(_OnnxJavaType, kind))
        self._run.run()
        self._arrays, self._handed = {}, {}
        self._turn += 1

    def _numbers(self, index: int) -> np.ndarray:
        dtype, shape = self._session._output(self._told[0][index])
        if shape is None:
            shape = tuple(int(size) for size in self._run.shape(index))
        data = memoryview(self._run.numbers(index))
        return np.frombuffer(data, dtype=dtype.newbyteorder("<")).astype(dtype).reshape(shape)


def _bytes(array: np.ndarray) -> Any:
    """A Java array of an array's bytes, little-endian.

    Made empty and then filled: one made of the bytes themselves takes ten times as long.
    """
    data = _Bytes(array.nbytes)
    if array.nbytes:
        flat = array.astype(array.dtype.newbyteorder("<"), copy=False).reshape(-1)
        memoryview(data).cast("B")[:] = memoryview(flat.view(np.int8)).cast("B")
    return data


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
        self._told: dict[str, tuple[np.dtype, tuple[int, ...] | None]] = {}

    def __del__(self) -> None:
        """Free the model's native memory as soon as homr lets go of it, not at Java's leisure."""
        session = getattr(self, "_session", None)
        if session is not None:
            session.close()

    def _output(self, name: str) -> tuple[np.dtype, tuple[int, ...] | None]:
        """The type of an output's numbers, and its shape where every run gives the same."""
        if name not in self._told:
            info = self._session.getOutputInfo().get(name).getInfo()
            shape = tuple(int(size) for size in info.getShape())
            self._told[name] = (
                _DTYPES[str(info.type.name())],
                shape if all(size > 0 for size in shape) else None,
            )
        return self._told[name]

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
        return IOBinding(self)

    def run_with_iobinding(self, iobinding: IOBinding, *_args: Any) -> None:
        iobinding._go()

    def run(self, output_names: list[str] | None, input_feed: dict[str, Any], *_: Any) -> list:
        binding = self.io_binding()
        for name in output_names or self._output_names:
            binding.bind_output(name)
        for name, value in input_feed.items():
            if isinstance(value, OrtValue):
                binding.bind_ortvalue_input(name, value)
            else:
                binding.bind_cpu_input(name, np.asarray(value))
        binding._go()
        return [value.numpy() for value in binding.get_outputs()]
