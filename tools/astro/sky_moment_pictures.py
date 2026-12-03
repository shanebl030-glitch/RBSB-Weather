#!/usr/bin/env python3
"""Pictures of the desktop sky at the 50 fixed moments in tests/data/sky_moments.json
(the same moments as the Android and Galaxy Watch pictures), for the before/after
comparison of the 2.5.2 Sun and Moon correction.

Works with the code before 2.5.2 too (it gives each moment the forecast's local time,
sunrise and sunset, which the old arc used), so the same script makes both sets:

    QT_QPA_PLATFORM=offscreen python3 tools/astro/sky_moment_pictures.py OUT_DIR [REPO]

REPO: the checkout whose rbsb_weather package is drawn (default: this one). Clear sky,
900 x 420 (the main window's card), wind from the west. No network.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(out: str, repo: str) -> int:
    sys.path.insert(0, repo)
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tests"))
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtWidgets import QApplication
    from fake_server import make_forecast
    from rbsb_weather import scene as sc
    from rbsb_weather.api import parse_forecast
    from rbsb_weather.models import Location

    _app = QApplication.instance() or QApplication([])
    with open(os.path.join(HERE, "..", "..", "tests", "data", "sky_moments.json")) as f:
        moments = json.load(f)["moments"]
    os.makedirs(out, exist_ok=True)
    w, h = 900, 420
    for i, m in enumerate(moments):
        d = make_forecast(m["lat"], m["lon"])
        d["timezone"] = m["tz"]
        d["current"].update(time=m["local"], weather_code=0, cloud_cover=0, wind_direction_10m=270,
                            is_day=1 if m["isDay"] else 0)
        d["daily"]["time"][0] = m["date"]
        d["daily"]["sunrise"][0] = m["sunrise"] or m["date"] + "T00:00"
        d["daily"]["sunset"][0] = m["sunset"] or m["date"] + "T00:00"
        fc = parse_forecast(d, Location(m["name"], m["lat"], m["lon"]))
        now = m["utcMs"] / 1000.0
        fc.fetched_at = now
        s = sc.WeatherScene(seed=7, scrim=False, rounded=0)
        s.resize(w, h)
        s.clock = lambda now=now: now
        s.set_conditions(sc.conditions_from_forecast(fc, now=now))
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        s.paint_scene(p, QRectF(0, 0, w, h))
        p.end()
        name = f"{i:02d}-{m['name'].replace(' ', '')}-{m['label']}-{m['local'].replace(':', '')}.png"
        img.save(os.path.join(out, name))
    print(f"{len(moments)} pictures in {out}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, "..", "..")))
