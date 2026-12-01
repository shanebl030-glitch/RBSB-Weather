"""The Sun and Moon where they really are (2.5.2, docs/SKY_PROJECTION.md).

The real positions (sky_positions.py) and their place on screen (sky_projection.py)
against the shared reference (tests/data/sky_reference.json: PyEphem 4.2.1,
cross-checked with Astropy 8.0.3; the same file in the Android and Galaxy Watch
repositories); the direction of travel in both hemispheres; the seasons; polar day
and night; no jumps where the panorama wraps or near the zenith; playback at the
right instant; the wind on screen; daylight from the Sun's real altitude; the scene
drawing them there; and the Moon's lit side measured from the pixels of the real
NASA-textured Moon the sky draws. These are the regression tests for the sky drawn
as a mirror image south of the equator (found by Shane, 30 Nov 2026).

Created By Shane BlackbuRn
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import unittest
from zoneinfo import ZoneInfo

from helpers import qapp

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QImage, QPainter

from fake_server import make_forecast
from rbsb_weather import scene as sc
from rbsb_weather import sky_positions as SPOS
from rbsb_weather import sky_projection as SP
from rbsb_weather.api import parse_forecast
from rbsb_weather.models import Location

REPORT: list[str] = []
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
REF_SHA256 = "1abc7060a50df218741ba5898f1a8fb59cdab86c88a329e2d12852ce257c8041"
UTC = dt.timezone.utc
W, H = 900, 420


def _load(name: str) -> tuple[bytes, dict]:
    with open(os.path.join(DATA, name), "rb") as f:
        raw = f.read()
    return raw, json.loads(raw)


RAW, REF = _load("sky_reference.json")
PLACES = {p["name"]: p for p in REF["places"]}
ROWS = REF["rows"]


def row_time(r: dict) -> dt.datetime:
    return dt.datetime.fromtimestamp(r["utcMs"] / 1000, UTC)


def row_place(r: dict) -> dict:
    return REF["places"][r["p"]]


def angle_diff(a: float, b: float) -> float:
    return abs((a - b + 540.0) % 360.0 - 180.0)


def at(zone: str, local: str) -> dt.datetime:
    return dt.datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(zone)).astimezone(UTC)


def fc_at(lat: float, lon: float, code: int = 0, wind_from=270.0):
    """A forecast for any place (the fake server's weather), clear sky, wind from wind_from."""
    d = make_forecast(lat, lon)
    d["current"].update(weather_code=code, wind_direction_10m=wind_from)
    fc = parse_forecast(d, Location("T", lat, lon))
    fc.fetched_at = 0.0
    return fc


def paint(scene: sc.WeatherScene, w: int = W, h: int = H) -> QImage:
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    scene.paint_scene(p, QRectF(0, 0, w, h))
    p.end()
    return img


def scene_at(t: dt.datetime, lat: float, lon: float, code: int = 0, w: int = W, h: int = H) -> sc.WeatherScene:
    s = sc.WeatherScene(seed=3, scrim=False, rounded=0)
    s.resize(w, h)
    s.clock = lambda: t.timestamp()
    s.set_conditions(sc.conditions_from_forecast(fc_at(lat, lon, code), now=t.timestamp()))
    return s


class TestSkyPositions(unittest.TestCase):
    def test_reference_file_is_the_shared_one(self):
        self.assertEqual(REF_SHA256, hashlib.sha256(RAW).hexdigest(),
                         "sky_reference.json differs from the copy in the other RBSB-Weather repositories")
        self.assertEqual(2520, len(ROWS))
        self.assertEqual(["Auckland", "East Tamaki", "Sydney", "London", "New York", "Singapore", "Tromso"],
                         [p["name"] for p in REF["places"]])

    def test_positions_match_the_reference(self):
        worst: dict[str, tuple[float, str]] = {}

        def note(k, v, where):
            if v > worst.get(k, (-1.0, ""))[0]:
                worst[k] = (v, where)

        for r in ROWS:
            p, t = row_place(r), row_time(r)
            s = SPOS.sky_at(t, p["lat"], p["lon"])
            where = f"{p['name']} {t:%Y-%m-%d %H:%M}Z"
            note("sun altitude", abs(s.sun.altitude - r["sunAlt"]), where)
            if r["sunAlt"] < 85:
                note("sun azimuth (on the sky)", angle_diff(s.sun.azimuth, r["sunAz"]) * math.cos(math.radians(r["sunAlt"])), where)
            note("moon altitude", abs(s.moon.altitude - r["moonAlt"]), where)
            if r["moonAlt"] < 85:
                note("moon azimuth (on the sky)", angle_diff(s.moon.azimuth, r["moonAz"]) * math.cos(math.radians(r["moonAlt"])), where)
            note("illumination", abs(s.illumination - r["illumination"]), where)
            if 0.03 <= r["illumination"] <= 0.97:
                note("bright limb", angle_diff(s.bright_limb, r["brightLimb"]), where)
            if SPOS.HORIZON < r["moonAlt"] < 85:
                note("parallactic angle", angle_diff(s.parallactic, r["parallactic"]), where)
        for k, (v, where) in worst.items():
            REPORT.append(f"{k:<26} worst {v:.4f}  ({where})")
        limits = {"sun altitude": 0.02, "sun azimuth (on the sky)": 0.02, "moon altitude": 0.01,
                  "moon azimuth (on the sky)": 0.01, "illumination": 0.0005, "bright limb": 0.05,
                  "parallactic angle": 0.05}
        for k, lim in limits.items():
            self.assertLess(worst[k][0], lim, f"{k}: {worst[k]}")

    def test_moon_up_agrees_with_the_reference(self):
        checked = 0
        for r in ROWS:
            if abs(r["moonAlt"] - SPOS.HORIZON) < 0.05:
                continue
            p = row_place(r)
            self.assertEqual(r["moonAlt"] > SPOS.HORIZON, SPOS.sky_at(row_time(r), p["lat"], p["lon"]).moon.up,
                             f"{p['name']} {row_time(r)}")
            checked += 1
        self.assertGreater(checked, 2400)

    def test_naive_time_is_utc(self):
        a = SPOS.sky_at(dt.datetime(2026, 12, 2, 1, 0), -36.8, 174.7)
        b = SPOS.sky_at(dt.datetime(2026, 12, 2, 1, 0, tzinfo=UTC), -36.8, 174.7)
        self.assertEqual(a, b)


class TestSkyProjection(unittest.TestCase):
    SIZES = REF["conventions"]["sizes"]

    def _fn(self, kind):
        return SP.place_rect if kind == "rect" else SP.place_round

    def test_placements_match_the_reference(self):
        worst = 0.0
        for pl in REF["placement"]:
            r = ROWS[pl["row"]]
            z = self.SIZES[pl["size"]]
            sun = pl["body"] == "sun"
            rad = min(z["width"], z["height"]) * (0.11 if sun else 0.09)
            body = "sun" if sun else "moon"
            x, y = self._fn(z["kind"])(r[body + "Az"], r[body + "Alt"], row_place(r)["lat"], 0, 0, z["width"], z["height"], rad)
            worst = max(worst, abs(x - pl["x"]), abs(y - pl["y"]))
        REPORT.append(f"placement: {len(REF['placement'])} reference placements, worst {worst:.5f} px")
        self.assertLess(worst, 0.01)
        self.assertGreater(len(REF["placement"]), 2500)

    def test_moon_turns_match_the_reference(self):
        worst = 0.0
        for lm in REF["limb"]:
            r = ROWS[lm["row"]]
            z = self.SIZES[lm["size"]]
            fn, lat = self._fn(z["kind"]), row_place(r)["lat"]
            rad = min(z["width"], z["height"]) * 0.09
            phi, rot = SP.moon_turn(r["brightLimb"], r["parallactic"], r["moonAz"], r["moonAlt"],
                                    lambda a, b: fn(a, b, lat, 0, 0, z["width"], z["height"], rad))
            worst = max(worst, angle_diff(phi, lm["screenAngle"]), angle_diff(rot, lm["rotation"]))
        REPORT.append(f"moon turn: {len(REF['limb'])} reference Moon turns, worst {worst:.5f} degrees")
        self.assertLess(worst, 0.01)

    def test_east_is_right_looking_north_and_left_looking_south(self):
        self.assertGreater(SP.place_rect(90, 10, -36.8, 0, 0, W, H, 40)[0], 450)
        self.assertLess(SP.place_rect(90, 10, 51.5, 0, 0, W, H, 40)[0], 450)
        self.assertAlmostEqual(SP.place_rect(0, 30, -36.8, 0, 0, W, H, 40)[0], 450.0, places=9)
        self.assertAlmostEqual(SP.place_rect(180, 30, 51.5, 0, 0, W, H, 40)[0], 450.0, places=9)
        self.assertAlmostEqual(SP.place_rect(180, 30, -36.8, 0, 0, W, H, 40)[0], 0.0, places=9)
        self.assertEqual(SP.east_is_right(1.352), -1.0)                 # Singapore faces south

    @staticmethod
    def _sun_track(lat, lon, day):
        t0 = dt.datetime.fromisoformat(day).replace(tzinfo=UTC) - dt.timedelta(hours=14)
        xs = []
        for m in range(0, 48 * 60, 2):
            s = SPOS.sky_at(t0 + dt.timedelta(minutes=m), lat, lon)
            if s.sun.up:
                xs.append(SP.place_rect(s.sun.azimuth, s.sun.altitude, lat, 0, 0, W, H, 46)[0])
        return xs

    def test_rise_on_the_right_in_the_south_and_on_the_left_in_the_north(self):
        for name in ("Auckland", "Sydney", "London", "New York"):
            p = PLACES[name]
            for day in ("2026-06-21", "2026-12-21", "2026-03-20"):
                xs = self._sun_track(p["lat"], p["lon"], day)
                steps = [b - a for a, b in zip(xs, xs[1:]) if abs(b - a) < 450]
                left, right = sum(1 for d in steps if d < 0), sum(1 for d in steps if d > 0)
                if p["lat"] < 0:
                    self.assertGreater(left, 50 * right, f"{name} {day} moves right to left ({left}/{right})")
                else:
                    self.assertGreater(right, 50 * left, f"{name} {day} moves left to right ({left}/{right})")

    def test_seasons_move_sunrise_and_the_midday_height(self):
        auck = PLACES["Auckland"]

        def sunrise(day):
            t = at("Pacific/Auckland", day + "T03:00")
            while not SPOS.sky_at(t, auck["lat"], auck["lon"]).sun.up:
                t += dt.timedelta(seconds=30)
            return SPOS.sky_at(t, auck["lat"], auck["lon"])

        # PyEphem, geometric, at the -0.833 degree horizon: 120.77 (ESE) and 61.13 (ENE)
        self.assertAlmostEqual(sunrise("2026-12-21").sun.azimuth, 120.77, delta=0.5)
        self.assertAlmostEqual(sunrise("2026-06-21").sun.azimuth, 61.13, delta=0.5)
        lon_ = PLACES["London"]

        def max_alt(day):
            t0 = dt.datetime.fromisoformat(day).replace(tzinfo=UTC)
            return max(SPOS.sky_at(t0 + dt.timedelta(minutes=m), lon_["lat"], lon_["lon"]).sun.altitude
                       for m in range(0, 24 * 60, 2))

        self.assertAlmostEqual(max_alt("2026-06-21"), 62.0, delta=0.5)
        self.assertAlmostEqual(max_alt("2026-12-21"), 15.0, delta=0.5)

    def test_polar_day_and_night(self):
        t = PLACES["Tromso"]
        t0 = dt.datetime(2026, 6, 21, tzinfo=UTC)
        june = [SPOS.sky_at(t0 + dt.timedelta(minutes=5 * k), t["lat"], t["lon"]) for k in range(24 * 12)]
        self.assertTrue(all(s.sun.up for s in june), "midnight Sun: up all day")
        lowest = min(june, key=lambda s: s.sun.altitude)
        self.assertLess(angle_diff(lowest.sun.azimuth, 0.0), 2.0)            # low in the north at midnight...
        self.assertGreater(abs(SP.delta(lowest.sun.azimuth, t["lat"])), 178)  # ...behind the viewer
        t0 = dt.datetime(2026, 12, 21, tzinfo=UTC)
        dec = [SPOS.sky_at(t0 + dt.timedelta(minutes=5 * k), t["lat"], t["lon"]) for k in range(24 * 12)]
        self.assertFalse(any(s.sun.up for s in dec), "polar night: never up")
        self.assertTrue(all(SP.daylight(s.sun.altitude) < 0.35 for s in dec))   # a dim noon twilight
        self.assertGreater(max(SP.twilight(s.sun.altitude) for s in dec), 0.5)

    def test_no_jump_where_the_panorama_wraps(self):
        t = PLACES["Tromso"]
        rad, prev, crossed = 46.0, None, False
        for m in range(6 * 60):
            s = SPOS.sky_at(dt.datetime(2026, 6, 20, 20, tzinfo=UTC) + dt.timedelta(minutes=m), t["lat"], t["lon"])
            x, _y = SP.place_rect(s.sun.azimuth, s.sun.altitude, t["lat"], 0, 0, W, H, rad)
            xs = [c[0] for c in SP.copies_rect(x, 0, W, rad)]
            crossed = crossed or len(xs) > 1
            if prev is not None:
                self.assertTrue(any(abs(a - b) < 3.0 for a in xs for b in prev), f"minute {m}: {prev} -> {xs}")
            prev = xs
        self.assertTrue(crossed)

    def test_no_copy_at_the_far_side_while_the_disc_is_clear_of_the_seam(self):
        x, _y = SP.place_rect(115.0, 5.0, -36.8, 0, 0, W, H, 46)
        self.assertEqual(1, len(SP.copies_rect(x, 0, W, 46)))
        near = SP.copies_rect(W - 46 * 0.5, 0, W, 46)
        self.assertEqual(2, len(near))
        self.assertTrue(0.4 <= near[1][1] <= 0.6)                     # fades in with the overlap
        on = SP.copies_rect(float(W), 0, W, 46)
        self.assertAlmostEqual(on[1][1], 1.0)                         # on the seam: both fully drawn
        self.assertAlmostEqual(on[0][0] - on[1][0], W)

    def test_smooth_near_the_zenith(self):
        s = PLACES["Singapore"]
        noon = at("Asia/Singapore", "2026-03-20T13:00")
        worst = travelled = 0.0
        prev = None
        for k in range(-900, 901):
            n = SPOS.sky_at(noon + dt.timedelta(seconds=k), s["lat"], s["lon"])
            x = SP.place_rect(n.sun.azimuth, n.sun.altitude, s["lat"], 0, 0, W, H, 46)[0]
            if prev is not None:
                worst = max(worst, abs(x - prev))
                travelled += abs(x - prev)
            prev = x
        REPORT.append(f"zenith: Singapore equinox noon, largest step {worst:.2f} px per second, "
                      f"{travelled:.0f} px travelled in 30 min")
        self.assertLess(worst, 3.0)
        self.assertGreater(travelled, 200)

    def test_the_screenshot_moment_from_shanes_phone(self):
        # East Tamaki, 30 Nov 2026 07:41 NZDT: the Sun low in the ESE, on the right; the Moon in
        # the NNW, just left of centre; its lit side up and to the right
        p = PLACES["East Tamaki"]
        s = SPOS.sky_at(at("Pacific/Auckland", "2026-11-30T07:41"), p["lat"], p["lon"])
        sx, sy = SP.place_rect(s.sun.azimuth, s.sun.altitude, p["lat"], 0, 0, W, H, 46)
        mx, my = SP.place_rect(s.moon.azimuth, s.moon.altitude, p["lat"], 0, 0, W, H, 38)
        self.assertTrue(sx > 650 and 350 <= mx <= 450 and my < sy, (sx, sy, mx, my))
        lit, _rot = SP.moon_turn(s.bright_limb, s.parallactic, s.moon.azimuth, s.moon.altitude,
                                 lambda a, b: SP.place_rect(a, b, p["lat"], 0, 0, W, H, 38))
        self.assertTrue(270 <= lit <= 360, lit)

    def test_wind_moves_with_the_sky_in_both_hemispheres(self):
        cf = sc.conditions_from_forecast
        self.assertGreater(cf(fc_at(-36.8, 174.8, wind_from=270)).wind_east, 0)
        self.assertLess(cf(fc_at(51.5, -0.1, wind_from=270)).wind_east, 0)
        self.assertLess(cf(fc_at(-36.8, 174.8, wind_from=90)).wind_east, 0)
        self.assertGreater(cf(fc_at(51.5, -0.1, wind_from=90)).wind_east, 0)
        self.assertAlmostEqual(abs(sc.wind_drift(225)), abs(cf(fc_at(51.5, -0.1, wind_from=225)).wind_east))

    def test_rain_and_clouds_move_with_the_wind_on_screen(self):
        qapp()
        for lat, expect_right in ((-36.8, True), (51.5, False)):          # wind from the west both times
            s = sc.WeatherScene(seed=2)
            s.resize(400, 200)
            s.set_conditions(sc.conditions_from_forecast(fc_at(lat, 0.0, code=63, wind_from=270)))
            xs = [d[0] for d in s._drops]
            cx = [cl["x"] for cl in s._clouds]
            s.advance(0.02)
            rain = [d[0] - x for d, x in zip(s._drops, xs) if abs(d[0] - x) < 50]
            self.assertEqual(sum(rain) > 0, expect_right, lat)
            clouds = [cl["x"] - x for cl, x in zip(s._clouds, cx) if abs(cl["x"] - x) < 50]   # (not wrapping round)
            self.assertTrue(clouds and all((d > 0) == expect_right for d in clouds), (lat, clouds))
            self.assertEqual(s.precip_direction() > 0, expect_right, lat)

    def test_daylight_from_the_suns_real_altitude(self):
        self.assertAlmostEqual(SP.daylight(SPOS.HORIZON), 0.5)
        self.assertAlmostEqual(SP.twilight(SPOS.HORIZON), 1.0)
        self.assertEqual(SP.daylight(10.0), 1.0)
        self.assertEqual(SP.daylight(-10.0), 0.0)
        self.assertEqual(SP.twilight(20.0), 0.0)
        p = PLACES["Auckland"]
        fc = fc_at(p["lat"], p["lon"])

        def c(local):
            return sc.conditions_from_forecast(fc, now=at("Pacific/Auckland", local).timestamp())

        self.assertEqual(c("2026-11-15T13:00").daylight, 1.0)
        self.assertEqual(c("2026-11-15T23:30").daylight, 0.0)
        self.assertEqual(c("2026-11-15T23:30").twilight, 0.0)
        dusk = c("2026-11-15T20:09")                                  # sunset 20:09 NZDT
        self.assertAlmostEqual(dusk.daylight, 0.5, delta=0.05)
        self.assertGreater(dusk.twilight, 0.9)


class TestSceneDrawsTheRealSky(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def test_scene_puts_them_where_the_projection_says(self):
        checked = 0
        for r in ROWS[::37]:
            p, t = row_place(r), row_time(r)
            s = scene_at(t, p["lat"], p["lon"])
            paint(s)
            n = SPOS.sky_at(dt.datetime.fromtimestamp(math.floor(t.timestamp()), UTC), p["lat"], p["lon"])
            if n.sun.up and s.cond.daylight > 0.05:
                x, y = SP.place_rect(n.sun.azimuth, n.sun.altitude, p["lat"], 0, 0, W, H, min(W, H) * 0.11)
                self.assertIsNotNone(s.sun_drawn)
                self.assertAlmostEqual(s.sun_drawn[0], x, places=6)
                self.assertAlmostEqual(s.sun_drawn[1], y, places=6)
                checked += 1
            if not n.sun.up:
                self.assertIsNone(s.sun_drawn)
            if n.moon.up:
                x, y = SP.place_rect(n.moon.azimuth, n.moon.altitude, p["lat"], 0, 0, W, H, min(W, H) * 0.09)
                self.assertIsNotNone(s.moon_drawn)
                self.assertAlmostEqual(s.moon_drawn[0], x, places=6)
                checked += 1
            else:
                self.assertIsNone(s.moon_drawn)
        self.assertGreater(checked, 40)

    def test_playback_shows_the_true_sky_for_that_instant(self):
        p = PLACES["Auckland"]
        fc = fc_at(p["lat"], p["lon"])
        now = at("Pacific/Auckland", "2026-11-30T07:41").timestamp()
        for off_h in (0, 3, 9, 20):
            off = off_h * 3600.0
            s = sc.WeatherScene()
            s.resize(W, H)
            s.clock = lambda o=off: now + o                           # as main_window sets it for playback
            s.set_conditions(sc.conditions_from_forecast(fc, now=now, offset_s=off))
            want = SPOS.sky_at(dt.datetime.fromtimestamp(now + off, UTC), p["lat"], p["lon"])
            got = s.sky()
            for a, b in ((want.sun.azimuth, got.sun.azimuth), (want.sun.altitude, got.sun.altitude),
                         (want.moon.azimuth, got.moon.azimuth), (want.moon.altitude, got.moon.altitude)):
                self.assertAlmostEqual(a, b, delta=0.01)
            self.assertAlmostEqual(SP.daylight(want.sun.altitude), s.cond.daylight, delta=0.01)

    def test_glides_with_the_clock(self):
        p = PLACES["Auckland"]
        t0 = at("Pacific/Auckland", "2026-12-02T10:00")
        s = scene_at(t0, p["lat"], p["lon"])
        xs = []
        for k in range(0, 600, 5):                                    # ten minutes, every 5 seconds
            s.clock = lambda k=k: t0.timestamp() + k
            paint(s)
            xs.append(s.sun_drawn[0])
        steps = [b - a for a, b in zip(xs, xs[1:])]
        self.assertTrue(all(d < 0 for d in steps), "the morning Sun moves right to left in Auckland")
        self.assertLess(max(abs(d) for d in steps), 1.0)              # sub-pixel steps every 5 s

    def test_sky_worked_out_once_a_second(self):
        from unittest import mock
        p = PLACES["London"]
        t0 = dt.datetime(2026, 12, 2, 12, tzinfo=UTC)
        s = scene_at(t0, p["lat"], p["lon"])
        with mock.patch.object(sc, "sky_at", wraps=sc.sky_at) as spy:
            for k in range(10):                                       # ten frames within one second
                s.clock = lambda k=k: t0.timestamp() + k * 0.09
                paint(s)
            self.assertEqual(spy.call_count, 1)

    def test_placeholder_sky_without_a_place(self):
        s = sc.WeatherScene()
        s.resize(W, H)
        s.set_conditions(sc.Conditions(sc.CLEAR, 0, daylight=1.0))
        paint(s)
        self.assertIsNotNone(s.sun_drawn)
        x, y = SP.place_rect(180.0, 60.0, 1.0, 0, 0, W, H, min(W, H) * 0.11)
        self.assertAlmostEqual(s.sun_drawn[0], x)
        self.assertAlmostEqual(s.sun_drawn[1], y)

    def test_moon_by_day_and_gone_below_the_horizon(self):
        # find a reference moment with the Moon up in daylight, and one with it down at night
        day = next(r for r in ROWS if r["moonAlt"] > 15 and r["sunAlt"] > 20)
        p = row_place(day)
        s = scene_at(row_time(day), p["lat"], p["lon"])
        paint(s)
        self.assertIsNotNone(s.moon_drawn)
        self.assertIsNotNone(s.sun_drawn)
        down = next(r for r in ROWS if r["moonAlt"] < -10 and r["sunAlt"] < -20)
        p = row_place(down)
        s = scene_at(row_time(down), p["lat"], p["lon"])
        paint(s)
        self.assertIsNone(s.moon_drawn)
        self.assertIsNone(s.sun_drawn)


def measured_lit_side(img: QImage, phase_angle: float) -> float:
    """Counter-clockwise-from-up direction of a rendered Moon's lit side, by fitting the
    ideal lit half of the disc to the picture (the texture's patches can't move it)."""
    n = img.width()
    xs, ys, zs, v = [], [], [], []
    for j in range(n):
        for i in range(n):
            x, y = (i + 0.5) / n * 2 - 1, 1 - (j + 0.5) / n * 2
            r2 = x * x + y * y
            px = img.pixel(i, j)
            if r2 >= 0.98 or (px >> 24) < 200:
                continue
            xs.append(x); ys.append(y); zs.append(math.sqrt(1 - r2))
            v.append(((px >> 16) & 0xFF) + ((px >> 8) & 0xFF) + (px & 0xFF))
    mean = sum(v) / len(v)
    vc = [a - mean for a in v]
    vv = sum(a * a for a in vc)
    inc = math.radians(phase_angle)
    best, best_d = -2.0, 0
    for d in range(360):
        t = math.radians(d)
        sx, sy, sz = math.sin(inc) * -math.sin(t), math.sin(inc) * math.cos(t), math.cos(inc)
        m = [1.0 if xs[k] * sx + ys[k] * sy + zs[k] * sz > 0 else 0.0 for k in range(len(xs))]
        mm = sum(m) / len(m)
        num = den = 0.0
        for k in range(len(m)):
            mc = m[k] - mm
            num += mc * vc[k]
            den += mc * mc
        c = num / (math.sqrt(den * vv) + 1e-9)
        if c > best:
            best, best_d = c, d
    return float(best_d)


class TestMoonLitSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = qapp()

    def test_lit_side_is_where_it_really_appears(self):
        from rbsb_weather.moon_render import render_moon
        picks = []
        by_place: dict[int, list] = {}
        for r in ROWS:
            if 2 < r["moonAlt"] < 80 and 0.10 <= r["illumination"] <= 0.97:
                by_place.setdefault(r["p"], []).append(r)
        for rows in by_place.values():
            picks += [r for i, r in enumerate(rows) if i % 9 == 0][:8]
        self.assertGreaterEqual(len(picks), 40)
        worst, sun_down, south, north = 0.0, 0, 0, 0
        for r in picks:
            p, t = row_place(r), row_time(r)
            s = scene_at(t, p["lat"], p["lon"])
            paint(s)
            self.assertIsNotNone(s.moon_lit_angle, f"{p['name']} {t}: no Moon drawn")
            n = SPOS.sky_at(dt.datetime.fromtimestamp(math.floor(t.timestamp()), UTC), p["lat"], p["lon"])
            phi, rot = SP.moon_turn(n.bright_limb, n.parallactic, n.moon.azimuth, n.moon.altitude,
                                    lambda a, b: SP.place_rect(a, b, p["lat"], 0, 0, W, H, min(W, H) * 0.09))
            self.assertAlmostEqual(phi, s.moon_lit_angle, places=6)
            # the picture the scene draws: render_moon with that turn (1-degree steps in its cache)
            pic = render_moon(96, n.phase_angle, n.bright_limb, s.cond.southern, rotation=rot)
            got = measured_lit_side(pic, n.phase_angle)
            err = angle_diff(got, phi)
            worst = max(worst, err)
            self.assertLess(err, 8.0, f"{p['name']} {t}: lit side measured at {got}, should be {phi}")
            sun_down += not n.sun.up
            if p["lat"] < 0:
                south += 1
            else:
                north += 1
        REPORT.append(f"moon lit side: {len(picks)} moments, worst {worst:.1f} degrees "
                      f"(sun down in {sun_down}; south {south}, north {north})")
        self.assertTrue(sun_down > 5 and south > 10 and north > 10)

    def test_drawn_moon_without_textures_is_turned_the_same_way(self):
        # the fallback drawn Moon (no phase angle known): lit on the right, turned to the lit angle
        s = sc.WeatherScene(scrim=False, rounded=0)
        s.resize(400, 400)
        for lit in (0.0, 90.0, 200.0, 300.0):
            sky = sc.SkyState(1.0, SPOS.Body(0, 0), SPOS.Body(0, 0), 0, 0, 90.0)   # half lit
            img = QImage(400, 400, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(0xFF000000)
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(sc.Qt.PenStyle.NoPen)
            s._paint_drawn_moon(p, 200, 200, 150, lit, sky)
            p.end()
            sx = sy = 0.0
            for j in range(50, 350, 4):
                for i in range(50, 350, 4):
                    if (img.pixel(i, j) & 0xFF) > 220:                 # the bright lit part
                        sx += i - 200
                        sy += 200 - j
            got = math.degrees(math.atan2(-sx, sy)) % 360
            self.assertLess(angle_diff(got, lit), 4.0, (lit, got))


def tearDownModule():
    if REPORT:
        print("\nsky results (2.5.2, docs/SKY_PROJECTION.md):")
        for line in REPORT:
            print("  " + line)


if __name__ == "__main__":
    unittest.main()
