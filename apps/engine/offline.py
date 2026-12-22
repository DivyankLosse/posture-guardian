"""Keeps the engine off the network.

MediaPipe's own builds send usage statistics to Google and offer no switch for it (mediapipe issue 6291). No pictures are
sent, but the apps promise to connect to nothing. On macOS the system refuses this process any network use. On Windows the
library reaches the network only through InternetOpenA, so that call is pointed at a function that returns nothing.
"""
import ctypes
import struct
import sys


def close():
    """Call before any pose model is created. Raises if the network could not be closed."""
    if sys.platform == "darwin":
        error = ctypes.c_char_p()
        if ctypes.CDLL("/usr/lib/libSystem.dylib").sandbox_init(b"(version 1)(allow default)(deny network*)", 0, ctypes.byref(error)):
            raise RuntimeError(f"could not close the network: {error.value}")
    elif sys.platform == "win32":
        from mediapipe.tasks.python.core import mediapipe_c_bindings
        _disconnect(mediapipe_c_bindings.load_raw_library()._handle)


def imports(read, library):
    """Yields (name, offset of its address slot) for each function taken from `library`. read(offset, size) reads the loaded module."""
    number = lambda offset, form: struct.unpack("<" + form, read(offset, struct.calcsize(form)))[0]  # noqa: E731

    def text(offset):
        out = b""
        while (byte := read(offset + len(out), 1)) != b"\0":
            out += byte
        return out.decode("ascii")

    header = number(0x3C, "I")
    entry = number(header + 24 + 112 + 8, "I")        # 64-bit optional header, second data directory: imports
    while name := number(entry + 12, "I"):
        if text(name).lower() == library:
            names, slots = number(entry, "I"), number(entry + 16, "I")
            while hint := number(names, "Q"):
                if not hint >> 63:                     # otherwise imported by number, without a name
                    yield text(hint + 2), slots
                names, slots = names + 8, slots + 8
        entry += 20


def _disconnect(module):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetProcAddress.restype, kernel.GetProcAddress.argtypes = ctypes.c_void_p, (ctypes.c_void_p, ctypes.c_char_p)
    kernel.GetModuleHandleW.restype = ctypes.c_void_p
    ctypes.WinDLL("user32")
    # GetCapture takes nothing and returns 0 in a program without windows, which the library reads as "no connection".
    nothing = kernel.GetProcAddress(kernel.GetModuleHandleW("user32.dll"), b"GetCapture")
    slots = [slot for name, slot in imports(lambda offset, size: ctypes.string_at(module + offset, size), "wininet.dll") if name == "InternetOpenA"]
    if not nothing or len(slots) != 1:
        raise RuntimeError("could not close the network: MediaPipe is not the build this was written for")
    place, before = ctypes.c_void_p(module + slots[0]), ctypes.c_ulong()
    if not kernel.VirtualProtect(place, ctypes.c_size_t(8), 4, ctypes.byref(before)):
        raise ctypes.WinError(ctypes.get_last_error())
    ctypes.c_uint64.from_address(place.value).value = nothing
    kernel.VirtualProtect(place, ctypes.c_size_t(8), before, ctypes.byref(before))
