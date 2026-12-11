"""Floating desktop weather widget: an animated scene with the temperature.

Frameless and draggable. By default it sits below normal windows like a
desktop gadget ("Keep on top" is optional). "Lock position" stops it being
dragged by accident (1.16). Right-click for options,
double-click to open the main window. Its position is remembered; if the
saved spot is no longer on any screen (e.g. a monitor was unplugged), it
moves back onto the primary screen.

Background behaviour (2.5.3): on X11 (e.g. Linux Mint Cinnamon) the widget is an
ordinary frameless window kept below other windows, marked to skip the taskbar,
workspace switcher and Alt-Tab (see x11_window_state.py for why it is no longer a Qt
Tool window). Weather updates only change its labels and scene: it never raises,
activates or re-shows itself, so a covered widget stays covered. Elsewhere (e.g.
Wayland) it keeps the Tool type used up to 2.5.2.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import logging
from typing import Optional

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QFont, QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QVBoxLayout, QWidget

from . import APP_NAME, AUTHOR_CREDIT
from . import x11_window_state
from .scene import WeatherScene
from .storage import WIDGET_SIZES


log = logging.getLogger(__name__)

# After each show, check the window manager has applied skip-taskbar/pager (it does so
# asynchronously); stop as soon as it has. Milliseconds after the show.
SKIP_CHECKS_MS = (0, 150, 600, 2000)


class DesktopWidget(QWidget):
    open_requested = pyqtSignal()
    refresh_requested = pyqtSignal()
    hide_requested = pyqtSignal()
    size_changed = pyqtSignal(str)
    on_top_changed = pyqtSignal(bool)
    locked_changed = pyqtSignal(bool)
    moved = pyqtSignal(int, int)
    alerts_requested = pyqtSignal()            # the warning line was clicked (2.4)

    def __init__(self, size: str = "medium", on_top: bool = False, locked: bool = False):
        super().__init__(None)
        self.size_name = size if size in WIDGET_SIZES else "medium"
        self.on_top = on_top
        self.locked = bool(locked)
        self._drag_from: Optional[QPoint] = None
        self._drag_moved = False
        self.setWindowTitle(f"{APP_NAME} widget")
        # 2.5.3: an ordinary window on X11 (not tied to the app's other windows)
        self.ordinary_window = x11_window_state.available()
        self._skip_step = 0
        self._skip_timer = QTimer(self)         # owned by the widget: never outlives it
        self._skip_timer.setSingleShot(True)
        self._skip_timer.timeout.connect(self._check_skip_states)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._apply_flags()
        self._apply_tooltip()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scene = WeatherScene(self, seed=11, scrim=True, rounded=16)
        self.scene.setMinimumSize(10, 10)
        outer.addWidget(self.scene)
        lay = QVBoxLayout(self.scene)
        lay.setContentsMargins(16, 10, 14, 12)
        self.place = QLabel()
        self.temp = QLabel()
        self.cond = QLabel()
        self.hilo = QLabel()
        self.updated = QLabel()                 # "↻ 19:30" - when the weather was last updated
        self.source = QLabel()                  # small line under the place: the weather provider (2.1.2)
        self.updated.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top = QHBoxLayout()                     # place on the left, last update top right
        left = QVBoxLayout()                    # the place, with its provider underneath
        left.setSpacing(0)
        left.addWidget(self.place)
        left.addWidget(self.source)
        top.addLayout(left)
        top.addStretch(1)
        top.addWidget(self.updated, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(top)
        lay.addStretch(1)
        lay.addWidget(self.temp)
        lay.addWidget(self.cond)
        lay.addWidget(self.hilo)
        self.alert = QLabel()                   # "⚠ Orange Heavy Rain Warning" under the provider (2.4);
        self.alert.setVisible(False)            # top left, clear of the mini forecast (bottom right)
        left.addSpacing(3)
        left.addWidget(self.alert, 0, Qt.AlignmentFlag.AlignLeft)
        self.alert.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        for lbl in (self.place, self.temp, self.cond, self.hilo, self.updated, self.source):
            if lbl is self.source:
                lbl.setStyleSheet("color: rgba(255,255,255,200); background: transparent;")
            elif lbl is not self.updated:
                lbl.setStyleSheet("color: white; background: transparent;")
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.scene.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        # the mini forecast (bottom right) keeps clear of this text
        self.scene.avoid_widgets = [self.place, self.source, self.temp, self.cond, self.hilo, self.updated,
                                    self.alert]
        self._apply_size()
        self.set_empty()

    # -------------------------------------------------------------- content
    def set_updated(self, text: str, tooltip: str = "", warn: bool = False) -> None:
        """The last-updated line, e.g. "↻ 19:30"; amber when the data is getting old."""
        self.updated.setText(text)
        self.updated.setToolTip(tooltip)
        # a soft dark pill keeps it readable over bright clouds or a sunny sky
        self.updated.setStyleSheet("background: rgba(0,0,0,85); border-radius: 6px; padding: 1px 6px; color: "
                                   + ("#ffd27a;" if warn else "rgba(255,255,255,235);"))
        self.updated.setVisible(bool(text))
        self.updated_warn = warn

    def set_source(self, text: str, tooltip: str = "") -> None:
        """The small provider line under the place, e.g. "Open-Meteo" or "MET Norway (backup)"."""
        self.source.setText(text)
        self.source.setToolTip(tooltip)
        self.source.setVisible(bool(text))

    def set_alert(self, text: str, bg: str = "", fg: str = "", tooltip: str = "") -> None:
        """The warning line ("" hides it). Click it to open the Warnings tab."""
        self.alert.setText(text)
        self.alert.setToolTip(tooltip)
        self.alert.setStyleSheet(f"background: {bg or '#f28c28'}; color: {fg or '#1f1300'}; "
                                 "border-radius: 6px; padding: 1px 7px; font-weight: bold;")
        self.alert.setVisible(bool(text))
        self.alert.setCursor(Qt.CursorShape.PointingHandCursor)

    def alert_text(self) -> str:
        return "" if self.alert.isHidden() else self.alert.text()

    def set_empty(self) -> None:
        self.set_alert("")
        self.set_updated("")
        self.set_source("")
        self.scene.set_forecast([], None, "C")
        self.place.setText(APP_NAME)
        self.temp.setText("–")
        self.cond.setText("Add a location in RBSB-Weather")
        self.hilo.setText("")

    def set_weather(self, place: str, temp: str, cond: str, hilo: str, conditions) -> None:
        self.place.setText(place)
        self.temp.setText(temp)
        self.cond.setText(cond)
        self.hilo.setText(hilo)
        self.scene.set_conditions(conditions)

    # --------------------------------------------------------------- layout
    def _apply_flags(self) -> None:
        base = Qt.WindowType.Window if self.ordinary_window else Qt.WindowType.Tool
        flags = base | Qt.WindowType.FramelessWindowHint
        flags |= (Qt.WindowType.WindowStaysOnTopHint if self.on_top
                  else Qt.WindowType.WindowStaysOnBottomHint)
        self.setWindowFlags(flags)

    def _apply_size(self) -> None:
        w, h = WIDGET_SIZES[self.size_name]
        self.setFixedSize(w, h)
        base = h / 170.0
        for lbl, pts, bold in ((self.place, 10.5, True), (self.temp, 30, True),
                               (self.cond, 11, False), (self.hilo, 9.5, False),
                               (self.updated, 8.5, False), (self.source, 7.5, False),
                               (self.alert, 7.5, True)):
            f = QFont(self.font())
            f.setPointSizeF(max(7.0 if lbl in (self.source, self.alert) else 7.5, pts * base)
                            if lbl in (self.updated, self.source, self.alert) else pts * base)
            f.setBold(bold)
            lbl.setFont(f)

    # ---------------------------------------------------- window manager (2.5.3)
    def native_id(self) -> int:
        """The X11 window id now. Not QWidget.winId(): after a window-flag change (Keep on
        top) Qt replaces the native window but winId() can still return the old one."""
        h = self.windowHandle()
        return int(h.winId()) if h is not None else int(self.winId())

    def showEvent(self, e):
        super().showEvent(e)
        if not self.ordinary_window:
            return
        wid = self.native_id()
        # before Qt maps the window: the window manager sees the states from the start
        x11_window_state.set_states_before_map(wid, x11_window_state.SKIP_STATES)
        self._skip_step = 0                     # (re)start the checks for this show
        self._skip_timer.start(SKIP_CHECKS_MS[0])

    def _check_skip_states(self) -> None:
        if not self.isVisible():
            return
        if x11_window_state.ensure_skip_states(self.native_id()):
            return                              # applied: nothing more to do
        self._skip_step += 1
        if self._skip_step < len(SKIP_CHECKS_MS):
            self._skip_timer.start(SKIP_CHECKS_MS[self._skip_step] - SKIP_CHECKS_MS[self._skip_step - 1])
        else:
            log.warning("desktop widget: the window manager hasn't applied skip-taskbar/pager "
                        "(it may show in the window list)")

    def skip_states(self) -> Optional[set]:
        """The widget's window-manager states (X11 only), for tests and diagnostics."""
        if not self.ordinary_window or not self.isVisible():
            return None
        return x11_window_state.get_states(self.native_id())

    def set_size_name(self, name: str) -> None:
        if name in WIDGET_SIZES and name != self.size_name:
            self.size_name = name
            self._apply_size()
            self.size_changed.emit(name)

    def set_on_top(self, on: bool) -> None:
        if bool(on) == self.on_top:
            return
        self.on_top = bool(on)
        was_visible = self.isVisible()
        pos = self.pos()
        self._apply_flags()           # changing flags hides the window
        if was_visible:
            self.move(pos)
            self.show()
        self.on_top_changed.emit(self.on_top)

    def set_locked(self, on: bool) -> None:
        """Lock (or unlock) the widget where it is: no dragging while locked."""
        if bool(on) == self.locked:
            return
        self.locked = bool(on)
        self._drag_from = None                 # a drag in progress ends here
        self._apply_tooltip()
        self.locked_changed.emit(self.locked)

    def _apply_tooltip(self) -> None:
        how = ("position locked (right-click → Lock position to move it)" if self.locked
               else "drag to move")
        self.setToolTip(f"{APP_NAME} – {how}, right-click for options, "
                        f"double-click to open.\n{AUTHOR_CREDIT}")

    def place_at(self, x: Optional[int], y: Optional[int]) -> None:
        """Move to a saved position, or a sensible default if it's off-screen."""
        if x is not None and y is not None:
            pt = QPoint(x + self.width() // 2, y + self.height() // 2)
            if QGuiApplication.screenAt(pt) is not None:
                self.move(x, y)
                return
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            self.move(40, 40)
            return
        g = screen.availableGeometry()
        self.move(g.right() - self.width() - 30, g.top() + 50)

    # ---------------------------------------------------------------- mouse
    def _on_alert(self, pos) -> bool:
        if self.alert.isHidden() or not self.alert.text():
            return False
        tl = self.alert.mapTo(self, QPoint(0, 0))
        return tl.x() <= pos.x() <= tl.x() + self.alert.width() and tl.y() <= pos.y() <= tl.y() + self.alert.height()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self._on_alert(e.position().toPoint()):
            self.alerts_requested.emit()
            e.accept()
            return
        if e.button() == Qt.MouseButton.LeftButton and not self.locked:
            self._drag_from = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._drag_moved = False
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag_from is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_from)
            self._drag_moved = True
            e.accept()

    def mouseReleaseEvent(self, e):
        if self._drag_from is not None and self._drag_moved:
            self.moved.emit(self.x(), self.y())
        self._drag_from = None

    def mouseDoubleClickEvent(self, e):
        self.open_requested.emit()

    def contextMenuEvent(self, e):
        self.build_menu().exec(e.globalPos())

    def build_menu(self) -> QMenu:
        m = QMenu(self)
        m.addAction("Open RBSB-Weather", self.open_requested.emit)
        m.addAction("Refresh", self.refresh_requested.emit)
        sub = m.addMenu("Size")
        grp = QActionGroup(m)
        for name in WIDGET_SIZES:
            a = QAction(name.capitalize(), m, checkable=True, checked=(name == self.size_name))
            a.triggered.connect(lambda _=False, n=name: self.set_size_name(n))
            grp.addAction(a)
            sub.addAction(a)
        top = QAction("Keep on top of windows", m, checkable=True, checked=self.on_top)
        top.triggered.connect(self.set_on_top)
        m.addAction(top)
        lock = QAction("Lock position", m, checkable=True, checked=self.locked)
        lock.triggered.connect(self.set_locked)
        m.addAction(lock)
        m.addSeparator()
        m.addAction("Hide widget", self.hide_requested.emit)
        return m
