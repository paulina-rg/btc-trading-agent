"""Guardia diagnóstica de RAM física; sin procesos, comandos o ajustes del sistema."""

import ctypes
import os
import queue
import threading
import time

from app.llm.errors import Failure, LLMError

GIB = 1024**3
START_BYTES = 21 * GIB // 4  # 5.25 GiB; authorized hardware margin (011.3).
REDUCED_START_BYTES = 19 * GIB // 4  # Only Qwen3 2048 diagnostic (011.4).
FLOOR_BYTES = 3 * GIB // 2


def available_physical_bytes():
    if os.name != "nt":
        raise OSError("Windows physical memory reader unavailable")

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (name, ctypes.c_uint64)
            for name in (
                "total_physical",
                "available_physical",
                "total_pagefile",
                "available_pagefile",
                "total_virtual",
                "available_virtual",
                "extended",
            )
        ]

    state = MemoryStatus()
    state.length = ctypes.sizeof(state)
    function = ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx
    function.argtypes = [ctypes.POINTER(MemoryStatus)]
    function.restype = ctypes.c_int
    if not function(ctypes.byref(state)):
        raise OSError("Physical memory measurement failed")
    return state.available_physical


class MemoryGuard:
    def __init__(
        self,
        reader=available_physical_bytes,
        *,
        interval=1,
        wait=time.sleep,
        clock=time.monotonic,
        entry_bytes=START_BYTES,
    ):
        if type(entry_bytes) is not int or entry_bytes not in (
            START_BYTES,
            REDUCED_START_BYTES,
        ):
            raise LLMError(Failure.CONFIG)
        self.entry_bytes = entry_bytes
        self.reader, self.interval, self.wait, self.clock = (
            reader,
            interval,
            wait,
            clock,
        )
        self.samples = []
        self.tripped = threading.Event()
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._thread = None
        self.ready = False

    def sample(self, stage):
        try:
            value = self.reader()
            if type(value) is not int or value < 0:
                raise ValueError("Invalid memory measurement")
        except (OSError, ValueError, TypeError):
            self.tripped.set()
            raise LLMError(Failure.RESOURCE) from None
        with self._lock:
            self.samples.append(
                {
                    "stage": stage,
                    "monotonic_seconds": self.clock(),
                    "available_physical_bytes": value,
                }
            )
        return value

    def preflight(self):
        # Tres medidas: una sola subida puntual no autoriza la carga/descarga.
        values = []
        for index in range(3):
            values.append(self.sample("preflight"))
            if index < 2:
                self.wait(self.interval)
        if min(values) < self.entry_bytes:
            self.tripped.set()
            raise LLMError(Failure.RESOURCE)
        self.ready = True

    def check(self, stage="guard"):
        if self.tripped.is_set() or self.sample(stage) < FLOOR_BYTES:
            self.tripped.set()
            raise LLMError(Failure.RESOURCE)

    def start(self):
        if not self.ready or self.tripped.is_set() or self._thread is not None:
            raise LLMError(Failure.RESOURCE)

        def monitor():
            while not self._stop.wait(self.interval):
                try:
                    self.check("during_inference")
                except LLMError:
                    return

        self._thread = threading.Thread(target=monitor, daemon=True)
        self._thread.start()

    def before_load(self):
        # Revalidar justo antes de una nueva carga; un modelo ya cargado usa el suelo.
        if (
            not self.ready
            or self.tripped.is_set()
            or self.sample("before_model_load") < self.entry_bytes
        ):
            self.tripped.set()
            raise LLMError(Failure.RESOURCE)

    def call(self, operation):
        if not self.ready or self._thread is None or not self._thread.is_alive():
            raise LLMError(Failure.RESOURCE)
        self.check("before_proposal")
        output = queue.Queue(maxsize=1)

        def run():
            try:
                output.put((True, operation()))
            except Exception as error:
                output.put((False, error))

        threading.Thread(target=run, daemon=True).start()
        while True:
            if self.tripped.is_set():
                raise LLMError(Failure.RESOURCE)
            try:
                success, result = output.get(timeout=0.05)
            except queue.Empty:
                continue
            self.check("after_proposal")
            if not success:
                raise result
            return result

    def close(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def snapshot(self):
        with self._lock:
            return [dict(sample) for sample in self.samples]
