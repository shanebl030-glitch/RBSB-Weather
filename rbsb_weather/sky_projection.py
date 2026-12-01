"""Where the Sun and Moon go on the screen.

A view of the real sky looking towards the equator (north from the Southern
Hemisphere, south from the Northern), the whole horizon across the width,
altitude up the height. Also the Moon's turn, so its lit side is as it really
appears, carried through the same projection; daylight and twilight from the
Sun's real altitude; and which way the wind moves things on screen.

The same formulas as RBSB-Weather for Android 0.7.3 (ui/scene/SkyProjection.kt)
and the Galaxy Watch: docs/SKY_PROJECTION.md. Plain Python (no Qt), unit tested
against the shared reference.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import math
from typing import Callable

from .sky_positions import HORIZON


def facing(lat: float) -> float:
    """The direction the view looks: north (0) from the Southern Hemisphere, south (180) from the Northern."""
    return 0.0 if lat < 0 else 180.0


def east_is_right(lat: float) -> float:
    """+1 when east is on the right of the screen (looking north), -1 when it is on the left."""
    return 1.0 if lat < 0 else -1.0


def delta(azimuth: float, lat: float) -> float:
    """Azimuth relative to the facing direction, in [-180, 180); positive = to the viewer's right."""
    return ((azimuth - facing(lat) + 540.0) % 360.0) - 180.0


def _vertical(alt: float, top: float, h: float, rad: float, base: float) -> float:
    apex = top + max(1.35 * rad, 0.2 * h)
    sy = (base - apex) / (90.0 - HORIZON)
    return base - (alt - HORIZON) * sy


def place_rect(azimuth: float, altitude: float, lat: float, left: float, top: float,
               w: float, h: float, rad: float) -> tuple[float, float]:
    """A rectangular scene: x from azimuth across the whole horizon, y from altitude.
    rad: the drawn disc's radius (it is just hidden below the bottom edge on the horizon)."""
    x = left + w * (0.5 + delta(azimuth, lat) / 360.0)
    y = _vertical(altitude, top, h, rad, top + h + 1.05 * rad)
    return x, y


def place_round(azimuth: float, altitude: float, lat: float, left: float, top: float,
                w: float, h: float, rad: float) -> tuple[float, float]:
    """A round scene (the watch): the horizon 80% down the circle, x scaled to the
    circle's width at each height. Kept here so all three apps share one module of formulas."""
    cx, cy, rr = left + w / 2.0, top + h / 2.0, min(w, h) / 2.0
    y = _vertical(altitude, top, h, rad, cy + 0.6 * rr + 1.05 * rad)
    half = math.sqrt(max(rr * rr - (y - cy) * (y - cy), 0.0))
    return cx + delta(azimuth, lat) / 180.0 * half, y


def copies_rect(x: float, left: float, w: float, rad: float) -> list[tuple[float, float]]:
    """Where to draw a body, with how strongly: its own position, plus a copy at the
    other end of the panorama (the point behind the viewer) while the body's disc
    overlaps that seam. The copy fades in with the overlap (fully drawn when the
    centre is on the seam), so the body slides off one side and onto the other with
    no jump, and its glow never appears at the far side while the disc is clear of
    the seam."""
    out = [(x, 1.0)]
    to_left, to_right = x - left, left + w - x
    reach = 1.05 * rad
    if to_left < reach:
        out.append((x + w, min(1.0, max(0.0, 1 - to_left / reach))))
    if to_right < reach:
        out.append((x - w, min(1.0, max(0.0, 1 - to_right / reach))))
    return out


def moon_turn(bright_limb: float, parallactic: float, azimuth: float, altitude: float,
              place: Callable[[float, float], tuple[float, float]]) -> tuple[float, float]:
    """The clockwise turn for the north-up Moon picture (render_moon's rotation) so
    the lit side is where it really appears: chi - q counter-clockwise from the
    zenith in the sky, carried onto the screen through `place` by a small step
    (docs/SKY_PROJECTION.md section 6). Returns (screen angle of the lit side,
    counter-clockwise from up; rotation)."""
    th = math.radians(bright_limb - parallactic)
    c = max(math.cos(math.radians(altitude)), 0.01)
    step = 0.01
    x1, y1 = place(azimuth, altitude)
    x2, y2 = place(azimuth - math.sin(th) * step / c, altitude + math.cos(th) * step)
    phi = math.degrees(math.atan2(-(x2 - x1), -(y2 - y1))) % 360.0
    rot = (bright_limb - phi) % 360.0
    return phi, rot


def daylight(sun_altitude: float) -> float:
    """0 night .. 1 day: 0.5 at sunrise and sunset, from the Sun's real altitude."""
    return min(1.0, max(0.0, 0.5 + (sun_altitude - HORIZON) / 12.0))


def twilight(sun_altitude: float) -> float:
    """Dawn and dusk glow, strongest at sunrise and sunset."""
    return max(0.0, 1.0 - abs(sun_altitude - HORIZON) / 6.0)


def warmth(sun_altitude: float) -> float:
    """The Sun's orange tint when it is low."""
    return max(twilight(sun_altitude), min(1.0, max(0.0, 1.0 - (sun_altitude - HORIZON) / 25.0)))
