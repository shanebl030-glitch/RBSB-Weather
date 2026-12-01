"""The Sun and Moon in the weather scene, drawn where they really are (2.5.2).

Before 2.5.2 both followed one fixed arc, rising bottom-left and setting
bottom-right everywhere; that was a mirror image south of the equator (found by
Shane, 30 Nov 2026). Now they are placed from their real azimuth and altitude
(docs/SKY_PROJECTION.md; the reference tests are in test_sky_projection.py). These
tests keep the scene behaviour the arc tests covered: the Moon by day and by night,
gone below the horizon, the pale daytime Moon, and the Moon-tab rise/set times."""

from __future__ import annotations

import datetime as dt
import time
import unittest

from helpers import qapp

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QImage, QPainter

from rbsb_weather import moon as M
from rbsb_weather import scene as sc
from rbsb_weather import sky_projection as SP

UTC = dt.timezone.utc
REPORT: list[str] = []
R = QRectF(0, 0, 420, 160)


class TestMoonPass(unittest.TestCase):
    def test_moon_pass_matches_rise_set(self):
        """moon_pass agrees with the Moon tab's rise/set times, which
        are checked against PyEphem elsewhere."""
        from zoneinfo import ZoneInfo
        worst = 0.0
        checked = 0
        for name, lat, lon, tzn in (("Auckland", -36.85, 174.76, "Pacific/Auckland"),
                                    ("London", 51.51, -0.13, "Europe/London"),
                                    ("Quito", -0.18, -78.47, "America/Guayaquil")):
            tz = ZoneInfo(tzn)
            for d in range(0, 20, 3):
                day = dt.date(2026, 11, 1) + dt.timedelta(days=d)
                rise, sett = M.rise_set(day, lat, lon, tz)
                if rise is None:
                    continue
                t = rise + dt.timedelta(minutes=45)
                up, prise, pset = M.moon_pass(t, lat, lon)
                self.assertTrue(up, (name, day))
                worst = max(worst, abs((prise - rise).total_seconds()))
                nxt = [s for s in (M.rise_set(day, lat, lon, tz)[1], M.rise_set(day + dt.timedelta(days=1), lat, lon, tz)[1])
                       if s is not None and s > rise]
                if nxt:
                    worst = max(worst, abs((pset - nxt[0]).total_seconds()))
                checked += 1
        REPORT.append(f"Moon arc rise/set vs Moon tab: worst {worst:.0f} s over {checked} passes")
        self.assertGreater(checked, 12)
        self.assertLess(worst, 60)

    def test_moon_pass_when_down_and_speed(self):
        # pick a moment just before a moonrise: the Moon is down
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Pacific/Auckland")
        rise, _ = M.rise_set(dt.date(2026, 11, 16), -36.85, 174.76, tz)
        up, a, b = M.moon_pass(rise - dt.timedelta(minutes=10), -36.85, 174.76)
        self.assertEqual((up, a, b), (False, None, None))
        t0 = time.perf_counter()
        for i in range(10):
            M.moon_pass(rise + dt.timedelta(hours=1 + i * 0.3), -36.85, 174.76)
        ms = (time.perf_counter() - t0) * 100
        REPORT.append(f"moon_pass: {ms:.1f} ms per call")
        self.assertLess(ms, 100)


class TestSceneDrawsTheSunAndMoon(unittest.TestCase):
    """Placeholder conditions (no place): the bodies at fixed azimuth/altitude."""

    @classmethod
    def setUpClass(cls):
        qapp()

    def scene_img(self, cond, now=0.0):
        s = sc.WeatherScene()
        s.resize(int(R.width()), int(R.height()))
        s.clock = lambda: now
        s.set_conditions(cond)
        img = QImage(int(R.width()), int(R.height()), QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        s.paint_scene(p, R)
        p.end()
        return s, img

    MOON = dict(moon_phase_angle=60, moon_limb=270, moon_rotation=0.0)

    def expected(self, az, alt, body="moon"):
        rad = min(R.width(), R.height()) * (0.09 if body == "moon" else 0.11)
        return SP.place_rect(az, alt, 1.0, 0, 0, R.width(), R.height(), rad)

    def test_moon_visible_in_daytime_when_above_horizon(self):
        """1.10.1: the Moon is shown by day whenever it's really up (not just at night)."""
        c = sc.Conditions(sc.CLEAR, 0, daylight=1.0, moon_azimuth=200, moon_altitude=30, **self.MOON)
        s, img = self.scene_img(c)
        self.assertIsNotNone(s.moon_drawn)
        self.assertAlmostEqual(s.moon_drawn[0], self.expected(200, 30)[0], places=6)
        # pale but visible: the lit side brightens the blue sky
        _, sky = self.scene_img(sc.Conditions(sc.CLEAR, 0, daylight=1.0, moon_azimuth=200, moon_altitude=-30))
        x, y = int(s.moon_drawn[0]), int(s.moon_drawn[1])
        off = int(R.height() * 0.09 * 0.6)
        lit = max(img.pixelColor(x - off, y).lightness(), img.pixelColor(x + off, y).lightness(),
                  img.pixelColor(x, y - off).lightness(), img.pixelColor(x, y + off).lightness())
        self.assertGreater(lit, sky.pixelColor(x, y).lightness() + 15)

    def test_sun_and_moon_together_each_at_its_own_place(self):
        c = sc.Conditions(sc.CLEAR, 0, daylight=1.0, sun_azimuth=150, sun_altitude=40,
                          moon_azimuth=240, moon_altitude=20, **self.MOON)
        s, _ = self.scene_img(c)
        for drawn, (x, y) in ((s.sun_drawn, self.expected(150, 40, "sun")), (s.moon_drawn, self.expected(240, 20))):
            self.assertIsNotNone(drawn)
            self.assertAlmostEqual(drawn[0], x, places=6)
            self.assertAlmostEqual(drawn[1], y, places=6)

    def test_moon_disappears_below_horizon_day_and_night(self):
        for daylight in (1.0, 0.5, 0.0):
            up = sc.Conditions(sc.CLEAR, 0, daylight=daylight, moon_altitude=-0.5, **self.MOON)
            self.assertIsNotNone(self.scene_img(up)[0].moon_drawn, daylight)          # rim still above
            down = sc.Conditions(sc.CLEAR, 0, daylight=daylight, moon_altitude=-0.9, **self.MOON)
            self.assertIsNone(self.scene_img(down)[0].moon_drawn, daylight)          # set
            sun_down = sc.Conditions(sc.CLEAR, 0, daylight=daylight, sun_altitude=-1.0)
            self.assertIsNone(self.scene_img(sun_down)[0].sun_drawn, daylight)

    def test_night_moon_unchanged(self):
        c = sc.Conditions(sc.CLEAR, 0, daylight=0.0, sun_altitude=-30, moon_azimuth=10, moon_altitude=40, **self.MOON)
        s, img = self.scene_img(c)
        self.assertIsNotNone(s.moon_drawn)
        self.assertIsNone(s.sun_drawn)
        # at night the dark side shows (earthshine disc), as before 1.10.1
        x, y = int(s.moon_drawn[0]), int(s.moon_drawn[1])
        self.assertGreater(img.pixelColor(x, y).alpha(), 0)

    def test_on_the_horizon_just_hidden(self):
        # at the horizon (-0.833) the disc sits just below the bottom edge, as the arc did
        x, y = self.expected(0, -0.833)
        self.assertGreater(y - min(R.width(), R.height()) * 0.09, R.bottom())

    def test_forecast_conditions_carry_the_place(self):
        from test_scene import _fc
        fc = _fc(now="2026-11-15T13:05")
        now = time.time()
        c = sc.conditions_from_forecast(fc, now=now)
        self.assertEqual((c.latitude, c.longitude), (fc.location.latitude, fc.location.longitude))
        self.assertIsNotNone(c.moon_phase_angle)
        s, _ = self.scene_img(c, now=now)
        self.assertEqual(s.moon_drawn is not None, s.sky().moon.up)


def tearDownModule():
    print("\n--- arc results ---")
    for line in REPORT:
        print("  " + line)


if __name__ == "__main__":
    unittest.main()
