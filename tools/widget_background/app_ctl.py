# Created By Shane BlackbuRn. Used by bg_test.sh.
# RBSB-Weather Desktop as the real app (tray, desktop widget, main window in the tray), with the
# test suite's local weather server and a command file for the test script:
#   refresh | show_main | hide_main | ontop 1|0 | widget 0|1 | ping (another app window appears
#   for 3 s without taking focus, like an RBSB-Weather window opening during an update) | quit
# Every PERIOD seconds (0 = never) it refreshes like the automatic update timer.
import os, sys, logging, time
repo, period, ctl = sys.argv[1], float(sys.argv[2]), sys.argv[3]
sys.path.insert(0, repo); sys.path.insert(0, os.path.join(repo, "tests"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
from fake_server import FakeServer
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QApplication, QWidget
srv = FakeServer().start()
from rbsb_weather import clouds; clouds.CLOUD_URL = srv.cloud_url
app = QApplication(["rbsb-weather"]); app.setQuitOnLastWindowClosed(False)
from rbsb_weather.api import OpenMeteoClient
from rbsb_weather.main_window import MainWindow
w = MainWindow(client=OpenMeteoClient(srv.forecast_url, srv.geocode_url, timeout=3))
ping = QWidget(); ping.setWindowTitle("RBSB-Weather ping"); ping.resize(80, 50); ping.move(1450, 880)
ping.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
n = [0]
def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def refresh(kind="auto"):
    n[0] += 1; say(f"REFRESH {n[0]} ({kind})"); w.refresh_selected(force=True)
if period > 0:
    t = QTimer(); t.timeout.connect(refresh); t.start(int(period * 1000))
def poll():
    try:
        cmds = open(ctl).read().split("\n"); open(ctl, "w").close()
    except OSError:
        return
    for c in filter(None, (c.strip() for c in cmds)):
        say("CMD", c)
        try: run(c)
        except Exception as e: say("CMD ERROR", c, repr(e))
def run(c):
    if True:
        a = c.split()
        if a[0] == "refresh": refresh("manual")
        elif a[0] == "show_main": w.show_normal()
        elif a[0] == "hide_main": w.hide()
        elif a[0] == "ontop": w.desktop_widget.set_on_top(a[1] == "1")
        elif a[0] == "widget": w.set_desktop_widget(a[1] == "1")
        elif a[0] == "ping": ping.show(); QTimer.singleShot(3000, ping.hide)
        elif a[0] == "states":
            dw = w.desktop_widget; say("STATES", getattr(dw, "ordinary_window", "n/a (2.5.2)"), sorted((dw.skip_states() if hasattr(dw, "skip_states") else None) or []))
        elif a[0] == "quit": app.quit()
pt = QTimer(); pt.timeout.connect(poll); pt.start(200)
app.exec()
