#!/usr/bin/env python3
"""A time-lapse of the desktop sky over one day at one place, as PNG frames, for the
before/after recordings of the 2.5.2 Sun and Moon correction.

Works with the code before 2.5.2 as well (each frame gets the forecast's local time and
that day's sunrise and sunset, which the old arc used), so the same script draws both:

    QT_QPA_PLATFORM=offscreen python3 tools/astro/sky_timelapse.py OUT_DIR PLACE START_UTC HOURS [REPO]

PLACE: one of the reference places (Auckland, East Tamaki, Sydney, London, New York,
Singapore, Tromso). START_UTC: e.g. 2026-12-01T16:00. 360 frames over HOURS hours
(play at 30 frames a second: 12 s). Partly cloudy, wind from the west at 25 km/h, so
the cloud drift shows too; the clouds move at their real-time speed between frames.
No network. Join the frames with ffmpeg.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = 360
ZONES = {"Auckland": "Pacific/Auckland", "East Tamaki": "Pacific/Auckland", "Sydney": "Australia/Sydney",
         "London": "Europe/London", "New York": "America/New_York", "Singapore": "Asia/Singapore",
         "Tromso": "Europe/Oslo"}


def main(out: str, place: str, start: str, hours: float, repo: str) -> int:
    sys.path.insert(0, repo)
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tests"))
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QImage, QPainter
    from PyQt6.QtWidgets import QApplication
    from fake_server import make_forecast
    from rbsb_weather import scene as sc
    from rbsb_weather.api import parse_forecast
    from rbsb_weather.models import Location

    _app = QApplication.instance() or QApplication([])
    with open(os.path.join(HERE, "..", "..", "tests", "data", "sky_reference.json")) as f:
        p = next(x for x in json.load(f)["places"] if x["name"] == place)
    zone = ZoneInfo(ZONES[place])
    t0 = dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc)
    os.makedirs(out, exist_ok=True)
    w, h = 900, 420
    s = sc.WeatherScene(seed=7, scrim=False, rounded=0)
    s.resize(w, h)
    try:
        import ephem                                       # sunrise/sunset for the old arc (before 2.5.2)
    except ImportError:
        ephem = None

    def sun_times(local_date):
        if ephem is None:
            return local_date.isoformat() + "T06:00", local_date.isoformat() + "T20:00"
        o = ephem.Observer()
        o.lat, o.lon, o.pressure, o.horizon = str(p["lat"]), str(p["lon"]), 0, "-0:50"
        o.date = dt.datetime.combine(local_date, dt.time(12), zone).astimezone(dt.timezone.utc).replace(tzinfo=None)
        try:
            r = ephem.to_timezone(o.previous_rising(ephem.Sun()), zone)
            st = ephem.to_timezone(o.next_setting(ephem.Sun()), zone)
            return r.strftime("%Y-%m-%dT%H:%M"), st.strftime("%Y-%m-%dT%H:%M")
        except (ephem.AlwaysUpError, ephem.NeverUpError):
            return local_date.isoformat() + "T00:00", local_date.isoformat() + "T00:00"

    for i in range(FRAMES):
        t = t0 + dt.timedelta(hours=hours * i / (FRAMES - 1))
        local = t.astimezone(zone)
        d = make_forecast(p["lat"], p["lon"])
        d["timezone"] = ZONES[place]
        rise, sset = sun_times(local.date())
        d["current"].update(time=local.strftime("%Y-%m-%dT%H:%M"), weather_code=2, cloud_cover=45,
                            wind_direction_10m=270, wind_speed_10m=25.0,
                            is_day=1 if rise <= local.strftime("%Y-%m-%dT%H:%M") < sset else 0)
        d["daily"]["time"][0] = local.date().isoformat()
        d["daily"]["sunrise"][0], d["daily"]["sunset"][0] = rise, sset
        fc = parse_forecast(d, Location(place, p["lat"], p["lon"]))
        now = t.timestamp()
        fc.fetched_at = now
        s.clock = lambda now=now: now
        s.set_conditions(sc.conditions_from_forecast(fc, now=now))
        s.advance(1 / 30)
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        q = QPainter(img)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        s.paint_scene(q, QRectF(0, 0, w, h))
        q.setPen(QColor(255, 255, 255))
        q.setFont(QFont("DejaVu Sans", 15, QFont.Weight.Bold))
        q.drawText(QRectF(14, 10, w - 28, 30), Qt.AlignmentFlag.AlignLeft,
                   f"{place}  {local:%a %d %b %Y  %H:%M}")
        q.end()
        img.save(os.path.join(out, f"f{i:04d}.png"))
    print(f"{FRAMES} frames in {out}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]),
                  os.path.abspath(sys.argv[5]) if len(sys.argv) > 5 else os.path.join(HERE, "..", "..")))
