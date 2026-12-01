"""Read-only Windows process ownership checks for the bounded operator."""

import ctypes
import os
from datetime import UTC, datetime


def parent_pid(process_id):
    if os.name != "nt":
        raise OSError("Windows process ownership reader required")
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [
            ("size", wintypes.DWORD),
            ("usage", wintypes.DWORD),
            ("pid", wintypes.DWORD),
            ("heap", ctypes.c_size_t),
            ("module", wintypes.DWORD),
            ("threads", wintypes.DWORD),
            ("parent", wintypes.DWORD),
            ("priority", wintypes.LONG),
            ("flags", wintypes.DWORD),
            ("name", wintypes.WCHAR * 260),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateToolhelp32Snapshot(2, 0)
    if handle == ctypes.c_void_p(-1).value:
        raise OSError("Process snapshot unavailable")
    try:
        entry = Entry()
        entry.size = ctypes.sizeof(entry)
        valid = kernel.Process32FirstW(handle, ctypes.byref(entry))
        while valid:
            if entry.pid == process_id:
                return entry.parent
            valid = kernel.Process32NextW(handle, ctypes.byref(entry))
        raise OSError("Process not found")
    finally:
        kernel.CloseHandle(handle)


def owned_record(record, launcher_pid, started_after, *, reader=parent_pid):
    if not isinstance(record, dict):
        return False
    try:
        if (
            type(record.get("pid")) is not int
            or record["pid"] <= 0
            or record.get("executable") != r"D:\AI-Dev\ollama\app\ollama.exe"
        ):
            return False
        started = datetime.fromisoformat(record["started_utc"])
        if started.utcoffset() is None or not started_after <= started <= datetime.now(
            UTC
        ):
            return False
        return reader(record["pid"]) == launcher_pid
    except (KeyError, TypeError, ValueError, OSError):
        return False
