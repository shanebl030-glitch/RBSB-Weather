"""Where the Sun and Moon really are in a place's sky at an instant.

Azimuth and altitude (the Moon as seen from the ground, with its parallax), the
Moon's bright limb and parallactic angle, and its phase. Worked out locally from
the Meeus series already in moon.py plus the topocentric correction (Meeus,
"Astronomical Algorithms", ch. 40). The same formulas as RBSB-Weather for Android
0.7.3 (data/SkyPositions.kt) and the Galaxy Watch. The method and its measured
accuracy are in docs/SKY_PROJECTION.md; the shared reference (PyEphem 4.2.1,
cross-checked with Astropy) is tests/data/sky_reference.json.

Created By Shane BlackbuRn
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass

from . import moon as _moon

# A body is up when its centre's geometric altitude is above this (refraction plus
# the disc's radius, as almanacs use for sunrise and sunset).
HORIZON = -0.833


@dataclass(frozen=True)
class Body:
    """azimuth: degrees from north through east; altitude: degrees, geometric."""
    azimuth: float
    altitude: float

    @property
    def up(self) -> bool:
        return self.altitude > HORIZON


@dataclass(frozen=True)
class SkyNow:
    """bright_limb: position angle of the Moon's bright limb (from celestial north
    through east). parallactic: the Moon's parallactic angle q. Seen from the ground
    the lit side points bright_limb - parallactic counter-clockwise from the zenith."""
    sun: Body
    moon: Body
    bright_limb: float
    parallactic: float
    phase_angle: float
    illumination: float


def alt_az(hour_angle: float, dec: float, lat: float) -> Body:
    """Azimuth and altitude from hour angle and declination (degrees), Meeus 13.5-13.6."""
    h, de, la = math.radians(hour_angle), math.radians(dec), math.radians(lat)
    alt = math.degrees(math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(h)))
    az = (math.degrees(math.atan2(math.sin(h), math.cos(h) * math.sin(la) - math.tan(de) * math.cos(la)))
          + 180.0) % 360.0
    return Body(az, alt)


def sky_at(t: dt.datetime, lat: float, lon: float) -> SkyNow:
    """The Sun and Moon for a place (degrees, east positive) at an instant."""
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    jd = _moon.julian_day(t)
    s = _moon.sun_position(jd)
    m = _moon.moon_position(jd)
    lst = _moon.gmst(jd) + lon
    sun = alt_az(lst - s.ra, s.dec, lat)

    # the Moon seen from the ground (observer at sea level), Meeus ch. 40
    pi = math.asin(6378.14 / m.dist_km)
    u = math.atan(0.99664719 * math.tan(math.radians(lat)))
    rho_sin = 0.99664719 * math.sin(u)
    rho_cos = math.cos(u)
    h = math.radians(lst - m.ra)
    de = math.radians(m.dec)
    d_ra = math.atan2(-rho_cos * math.sin(pi) * math.sin(h), math.cos(de) - rho_cos * math.sin(pi) * math.cos(h))
    dec2 = math.atan2((math.sin(de) - rho_sin * math.sin(pi)) * math.cos(d_ra),
                      math.cos(de) - rho_cos * math.sin(pi) * math.cos(h))
    ra2 = math.radians(m.ra) + d_ra
    h2 = h - d_ra
    moon = alt_az(math.degrees(h2), math.degrees(dec2), lat)

    a0, d0 = math.radians(s.ra), math.radians(s.dec)
    chi = math.degrees(math.atan2(math.cos(d0) * math.sin(a0 - ra2),
                                  math.sin(d0) * math.cos(dec2) - math.cos(d0) * math.sin(dec2) * math.cos(a0 - ra2))) % 360.0
    q = math.degrees(math.atan2(math.sin(h2), math.tan(math.radians(lat)) * math.cos(dec2)
                                - math.sin(dec2) * math.cos(h2))) % 360.0
    ph = _moon.moon_phase(t)
    return SkyNow(sun, moon, chi, q, ph.phase_angle, ph.illumination)
