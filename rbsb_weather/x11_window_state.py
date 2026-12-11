"""Window-manager states for the desktop widget on X11 (2.5.3).

Why this exists: up to 2.5.2 the desktop widget was a Qt "Tool" window. On X11 Qt
links every Tool window to its application's window group (WM_TRANSIENT_FOR = the
group leader, type UTILITY). Cinnamon's window manager (Muffin, like Mutter and
Metacity) lifts such a window to the highest layer of any window in its group
(`meta_window_x11_calculate_layer`, "promotion due to group membership") and keeps it
above them. So whenever any other RBSB-Weather window appeared, even briefly and
without focus, the widget left the bottom layer and was drawn above every other
application, although it still asked to be kept below.

From 2.5.3 the widget is an ordinary frameless window on X11, with no group link, so
those rules no longer apply to it. An ordinary window would show on the taskbar, the
workspace switcher and Alt-Tab, so this module asks the window manager to skip it
there, using the standard EWMH request (_NET_WM_STATE ClientMessage to the root
window, "source: application"). The window manager keeps those states on the window
for as long as it is mapped.

libX11 is part of every X11 desktop. If it can't be loaded, or the session isn't X11
(e.g. Wayland), `available()` is False and the widget keeps its pre-2.5.3 Tool type.
All calls are best effort: they never raise, and they log a reason once.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import ctypes
import ctypes.util
import logging
import os
from typing import Iterable, Optional

log = logging.getLogger(__name__)

SKIP_STATES = ("_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER")

_CLIENT_MESSAGE = 33                       # X11 event type ClientMessage
_NET_WM_STATE_ADD = 1
_SOURCE_APPLICATION = 1
_SUBSTRUCTURE_NOTIFY = 1 << 19
_SUBSTRUCTURE_REDIRECT = 1 << 20
_XA_ATOM = 4
_SUCCESS = 0
_PROP_MODE_APPEND = 2


class _XClientMessageEvent(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                ("display", ctypes.c_void_p), ("window", ctypes.c_ulong),
                ("message_type", ctypes.c_ulong), ("format", ctypes.c_int),
                ("data", ctypes.c_long * 5)]


class _XEvent(ctypes.Union):
    _fields_ = [("xclient", _XClientMessageEvent), ("pad", ctypes.c_long * 24)]


_ERROR_HANDLER = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)


class _X11:
    """One private Xlib connection to the same display Qt uses (opened on first use)."""

    def __init__(self) -> None:
        self.lib = None
        self.display = None
        self.reason = ""
        self._atoms: dict[str, int] = {}
        self._errors = 0
        self._handler = _ERROR_HANDLER(self._on_error)   # keep a reference while in use

    def _on_error(self, _display, _event) -> int:
        self._errors += 1                  # e.g. BadWindow if the widget closed meanwhile
        return 0

    def open(self) -> bool:
        if self.display:
            return True
        if self.reason:
            return False
        name = ctypes.util.find_library("X11") or "libX11.so.6"
        try:
            x = ctypes.CDLL(name)
            x.XOpenDisplay.restype = ctypes.c_void_p
            x.XOpenDisplay.argtypes = [ctypes.c_char_p]
            x.XInternAtom.restype = ctypes.c_ulong
            x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
            x.XDefaultRootWindow.restype = ctypes.c_ulong
            x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            x.XSendEvent.restype = ctypes.c_int
            x.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long,
                                     ctypes.POINTER(_XEvent)]
            x.XGetWindowProperty.restype = ctypes.c_int
            x.XGetWindowProperty.argtypes = [
                ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long,
                ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong),
                ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p)]
            x.XFree.argtypes = [ctypes.c_void_p]
            x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
            x.XFlush.argtypes = [ctypes.c_void_p]
            x.XCloseDisplay.argtypes = [ctypes.c_void_p]
            x.XChangeProperty.restype = ctypes.c_int
            x.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
                                          ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
            x.XSetErrorHandler.restype = ctypes.c_void_p
            x.XSetErrorHandler.argtypes = [ctypes.c_void_p]
        except (OSError, AttributeError) as e:
            self.reason = f"libX11 unusable ({e})"
            return False
        d = x.XOpenDisplay(os.environ.get("DISPLAY", "").encode() or None)
        if not d:
            self.reason = "could not open the X display"
            return False
        self.lib, self.display = x, d
        return True

    def atom(self, name: str) -> int:
        a = self._atoms.get(name)
        if a is None:
            a = self._atoms[name] = int(self.lib.XInternAtom(self.display, name.encode(), 0))
        return a

    def atom_name_map(self, names: Iterable[str]) -> dict[int, str]:
        return {self.atom(n): n for n in names}

    def guarded(self, fn):
        """Run fn with X errors on this connection counted, not fatal; True if none."""
        x = self.lib
        old = x.XSetErrorHandler(ctypes.cast(self._handler, ctypes.c_void_p))
        self._errors = 0
        try:
            result = fn()
            x.XSync(self.display, 0)      # errors for our requests arrive before this returns
        finally:
            x.XSetErrorHandler(old)
        return result, self._errors == 0

    def close(self) -> None:
        if self.display:
            try:
                self.lib.XCloseDisplay(self.display)
            except Exception:              # pragma: no cover - shutdown path
                pass
        self.display = None


_x11 = _X11()
_logged_unavailable = False


def is_x11_session() -> bool:
    """True when Qt is drawing through X11 (the "xcb" platform), as on Mint Cinnamon."""
    try:
        from PyQt6.QtGui import QGuiApplication
        return QGuiApplication.platformName() == "xcb"
    except Exception:
        return False


def available() -> bool:
    """X11 session and libX11 usable: the widget can be an ordinary window (2.5.3)."""
    global _logged_unavailable
    if os.environ.get("RBSB_WEATHER_WIDGET_TOOL") == "1":     # support switch: the old Tool type
        reason = "RBSB_WEATHER_WIDGET_TOOL=1"
    elif not is_x11_session():
        reason = "not an X11 session"
    elif not _x11.open():
        reason = _x11.reason
    else:
        return True
    if not _logged_unavailable:
        log.info("desktop widget: using the Tool window type (%s)", reason)
        _logged_unavailable = True
    return False


def get_states(wid: int) -> Optional[set[str]]:
    """The window's current _NET_WM_STATE atoms by name (only those this module knows
    by name: SKIP_*, BELOW, ABOVE, ...), or None if it can't be read."""
    if not _x11.open():
        return None
    x, d = _x11.lib, _x11.display
    known = _x11.atom_name_map(SKIP_STATES + ("_NET_WM_STATE_BELOW", "_NET_WM_STATE_ABOVE",
                                              "_NET_WM_STATE_DEMANDS_ATTENTION",
                                              "_NET_WM_STATE_HIDDEN", "_NET_WM_STATE_STICKY"))
    prop = _x11.atom("_NET_WM_STATE")
    rtype, rfmt = ctypes.c_ulong(), ctypes.c_int()
    nitems, after = ctypes.c_ulong(), ctypes.c_ulong()
    data = ctypes.c_void_p()

    def read():
        return x.XGetWindowProperty(d, int(wid), prop, 0, 64, 0, _XA_ATOM, ctypes.byref(rtype),
                                    ctypes.byref(rfmt), ctypes.byref(nitems), ctypes.byref(after),
                                    ctypes.byref(data))
    status, ok = _x11.guarded(read)
    try:
        if not ok or status != _SUCCESS:
            return None
        if not data.value or rfmt.value != 32:
            return set()
        atoms = ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))
        names = set()
        for i in range(nitems.value):
            n = known.get(int(atoms[i]))
            if n:
                names.add(n)
        return names
    finally:
        if data.value:
            x.XFree(data)


def add_states(wid: int, names: Iterable[str]) -> bool:
    """Ask the window manager to add EWMH states to a mapped window (two per message,
    as the standard allows). True if the requests were sent without an X error."""
    if not _x11.open():
        return False
    x, d = _x11.lib, _x11.display
    names = list(names)
    root = x.XDefaultRootWindow(d)

    def send():
        sent = True
        for i in range(0, len(names), 2):
            pair = names[i:i + 2]
            ev = _XEvent()
            c = ev.xclient
            c.type, c.send_event, c.display, c.window, c.format = _CLIENT_MESSAGE, 1, d, int(wid), 32
            c.message_type = _x11.atom("_NET_WM_STATE")
            c.data[0] = _NET_WM_STATE_ADD
            c.data[1] = _x11.atom(pair[0])
            c.data[2] = _x11.atom(pair[1]) if len(pair) > 1 else 0
            c.data[3] = _SOURCE_APPLICATION
            sent = x.XSendEvent(d, root, 0, _SUBSTRUCTURE_REDIRECT | _SUBSTRUCTURE_NOTIFY,
                                ctypes.byref(ev)) != 0 and sent
        x.XFlush(d)
        return sent
    sent, ok = _x11.guarded(send)
    return bool(sent) and ok


def set_states_before_map(wid: int, names: Iterable[str]) -> bool:
    """Put EWMH states on a window that isn't mapped yet, as the standard asks
    (append to _NET_WM_STATE; the window manager reads it when the window is mapped).
    Qt keeps states it doesn't manage itself when it maps the window, so the widget
    never appears on the taskbar, not even for a moment. True if written."""
    have = get_states(wid)
    if have is None:
        return False
    missing = [s for s in names if s not in have]
    if not missing:
        return True
    x, d = _x11.lib, _x11.display
    arr = (ctypes.c_ulong * len(missing))(*[_x11.atom(n) for n in missing])

    def write():
        x.XChangeProperty(d, int(wid), _x11.atom("_NET_WM_STATE"), _XA_ATOM, 32,
                          _PROP_MODE_APPEND, ctypes.cast(arr, ctypes.c_void_p), len(missing))
        x.XFlush(d)
    _, ok = _x11.guarded(write)
    return ok


def ensure_skip_states(wid: int) -> Optional[bool]:
    """Make sure the widget is off the taskbar, workspace switcher and Alt-Tab.

    Returns True when both states are already set, False when they were requested now
    (the window manager applies them asynchronously), None if X11 isn't usable."""
    have = get_states(wid)
    if have is None:
        return None
    missing = [s for s in SKIP_STATES if s not in have]
    if not missing:
        return True
    add_states(wid, missing)
    return False
