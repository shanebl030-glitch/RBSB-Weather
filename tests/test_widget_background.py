"""Desktop widget background behaviour (2.5.3).

Weather updates must never bring the widget above other applications or take focus.
Up to 2.5.2 the widget was a Qt Tool window, which X11 window managers (Cinnamon's
Muffin) tie to the app's other windows and lift above other applications whenever any
RBSB-Weather window appears. From 2.5.3 it is an ordinary frameless window on X11,
off the taskbar/pager through EWMH states (x11_window_state.py).

The offscreen tests run everywhere. The X11 tests need a real X display with a
window manager: set RBSB_TEST_X11_DISPLAY (e.g. ":77" with Cinnamon running);
otherwise they are skipped. The full stacking scenarios (covered widget, refreshes,
app windows opening, Always on Top, minimise/close) are in
tools/widget_background/bg_test.sh, run on Cinnamon.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from helpers import TempEnvTestCase, qapp

from PyQt6.QtCore import Qt

from rbsb_weather import x11_window_state
from rbsb_weather.desktop_widget import DesktopWidget

ROOT = Path(__file__).resolve().parents[1]
X11_DISPLAY = os.environ.get("RBSB_TEST_X11_DISPLAY", "")


class OffscreenFallbackTests(TempEnvTestCase):
    """Not an X11 session: the widget keeps the pre-2.5.3 Tool type, nothing breaks."""

    def test_tool_type_when_not_x11(self):
        qapp()
        self.assertFalse(x11_window_state.is_x11_session())
        self.assertFalse(x11_window_state.available())
        w = DesktopWidget()
        try:
            self.assertFalse(w.ordinary_window)
            flags = w.windowFlags()
            self.assertEqual(flags & Qt.WindowType.WindowType_Mask, Qt.WindowType.Tool)
            self.assertTrue(flags & Qt.WindowType.FramelessWindowHint)
            self.assertTrue(flags & Qt.WindowType.WindowStaysOnBottomHint)
            w.show()
            self.assertIsNone(w.skip_states())
            w.set_on_top(True)
            self.assertTrue(w.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
            self.assertFalse(w.windowFlags() & Qt.WindowType.WindowStaysOnBottomHint)
            self.assertTrue(w.isVisible())
            w.set_on_top(False)
            self.assertTrue(w.windowFlags() & Qt.WindowType.WindowStaysOnBottomHint)
        finally:
            w.close()
            w.deleteLater()

    def test_helper_never_raises_without_x(self):
        # a bogus window id and maybe no display: best effort, no exception
        for fn in (lambda: x11_window_state.get_states(0x7fffffff),
                   lambda: x11_window_state.add_states(0x7fffffff, x11_window_state.SKIP_STATES),
                   lambda: x11_window_state.ensure_skip_states(0x7fffffff),
                   lambda: x11_window_state.set_states_before_map(0x7fffffff, ("_NET_WM_STATE_BELOW",))):
            fn()

    def test_still_shows_without_activating(self):
        qapp()
        w = DesktopWidget()
        try:
            self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating))
            self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        finally:
            w.deleteLater()


class RefreshPathTests(unittest.TestCase):
    """Updates only change the widget's content: nothing in the app raises, activates or
    re-shows the widget outside turning it on and the Always on Top switch."""

    def test_no_raise_or_activate_of_the_widget(self):
        bad = re.compile(r"(desktop_widget|\bdw)\s*\.\s*(raise_|activateWindow|requestActivate|setWindowState)\s*\(")
        for f in (ROOT / "rbsb_weather").glob("*.py"):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                self.assertIsNone(bad.search(line), f"{f.name}:{n}: {line.strip()}")

    def test_widget_shown_only_when_turned_on(self):
        src = (ROOT / "rbsb_weather" / "main_window.py").read_text(encoding="utf-8")
        shows = [m.start() for m in re.finditer(r"\bdw\.show\(\)|desktop_widget\.show\(\)", src)]
        start = src.index("def set_desktop_widget")
        end = src.index("\n    def ", start + 10)
        self.assertTrue(shows, "the widget is shown somewhere")
        for pos in shows:
            self.assertTrue(start < pos < end, "widget.show() outside set_desktop_widget")
        widget_src = (ROOT / "rbsb_weather" / "desktop_widget.py").read_text(encoding="utf-8")
        # in the widget itself only the Always on Top switch re-shows it
        self.assertEqual(widget_src.count("self.show()"), 1)
        self.assertNotIn("self.raise_()", widget_src)
        self.assertNotIn("self.activateWindow()", widget_src)


_X11_PROBE = r"""
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
app = QApplication(["rbsb-weather"])
from rbsb_weather.desktop_widget import DesktopWidget
from rbsb_weather import x11_window_state as X
def pump(s):
    end = time.time() + s
    while time.time() < end:
        app.processEvents(); time.sleep(0.02)
out = {"platform": QApplication.platformName()}
w = DesktopWidget(on_top=False)
w.move(300, 200); w.show(); pump(2.5)
out["ordinary"] = w.ordinary_window
out["type_mask_is_window"] = (w.windowFlags() & Qt.WindowType.WindowType_Mask) == Qt.WindowType.Window
out["states"] = sorted(w.skip_states() or [])
out["pos"] = [w.x(), w.y()]
out["native_matches_handle"] = w.native_id() == int(w.windowHandle().winId())
w.set_on_top(True); pump(2.5)
out["on_top_states"] = sorted(w.skip_states() or [])
out["on_top_visible"] = w.isVisible()
import subprocess
out["on_top_xprop"] = subprocess.run(["xprop", "-id", str(w.native_id()), "_NET_WM_STATE"],
                                     capture_output=True, text=True).stdout
w.set_on_top(False); pump(2.5)
out["off_top_states"] = sorted(w.skip_states() or [])
w.hide(); pump(0.5); w.show(); pump(2.5)
out["reshow_states"] = sorted(w.skip_states() or [])
print("JSON" + json.dumps(out))
"""


@unittest.skipUnless(X11_DISPLAY, "set RBSB_TEST_X11_DISPLAY to a display with a window manager")
class X11WindowTests(unittest.TestCase):

    def _run(self, **env_extra) -> dict:
        env = dict(os.environ, DISPLAY=X11_DISPLAY, QT_QPA_PLATFORM="xcb", **env_extra)
        p = subprocess.run([sys.executable, "-c", _X11_PROBE, str(ROOT)], env=env,
                           capture_output=True, text=True, timeout=60)
        line = next((l for l in p.stdout.splitlines() if l.startswith("JSON")), None)
        self.assertIsNotNone(line, p.stdout + p.stderr)
        return json.loads(line[4:])

    def test_ordinary_window_off_taskbar_and_below(self):
        r = self._run()
        self.assertEqual(r["platform"], "xcb")
        self.assertTrue(r["ordinary"])
        self.assertTrue(r["type_mask_is_window"])
        for s in ("_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER", "_NET_WM_STATE_BELOW"):
            self.assertIn(s, r["states"])
        self.assertNotIn("_NET_WM_STATE_ABOVE", r["states"])
        self.assertEqual(r["pos"], [300, 200])

    def test_always_on_top_respected(self):
        r = self._run()
        self.assertTrue(r["on_top_visible"])
        self.assertIn("_NET_WM_STATE_ABOVE", r["on_top_states"])
        # cross-check with xprop: the window the user sees, not just our own reading
        self.assertIn("_NET_WM_STATE_SKIP_TASKBAR", r["on_top_xprop"])
        self.assertIn("_NET_WM_STATE_ABOVE", r["on_top_xprop"])
        self.assertNotIn("_NET_WM_STATE_BELOW", r["on_top_states"])
        for key in ("on_top_states", "off_top_states", "reshow_states"):
            self.assertIn("_NET_WM_STATE_SKIP_TASKBAR", r[key], key)
            self.assertIn("_NET_WM_STATE_SKIP_PAGER", r[key], key)
        self.assertIn("_NET_WM_STATE_BELOW", r["off_top_states"])
        self.assertNotIn("_NET_WM_STATE_ABOVE", r["off_top_states"])

    def test_support_switch_restores_tool_type(self):
        r = self._run(RBSB_WEATHER_WIDGET_TOOL="1")
        self.assertFalse(r["ordinary"])
        self.assertFalse(r["type_mask_is_window"])


if __name__ == "__main__":
    unittest.main()
