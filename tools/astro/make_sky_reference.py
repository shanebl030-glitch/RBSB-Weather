#!/usr/bin/env python3
"""Shared astronomical reference for the RBSB-Weather sky (Desktop, Android, widget, Galaxy Watch).

Writes sky_reference.json: Sun and Moon positions from PyEphem (topocentric, geometric, no
refraction), each row cross-checked against Astropy, plus the expected screen placement and Moon
turn worked out by the reference implementation of the projection in docs/SKY_PROJECTION.md.
The same file is committed to every repository; each repository's tests check its SHA-256.

Usage:   python3 make_sky_reference.py OUT.json
Needs:   ephem==4.2.1  astropy==8.0.3  (pinned: the versions the published file was made with)
Created By Shane BlackbuRn
"""
import datetime as dt
import json
import math
import sys

import ephem
import astropy
import numpy as np
import warnings
from astropy.time import Time
from astropy.coordinates import AltAz, EarthLocation, get_body
import astropy.units as u

warnings.filterwarnings("ignore")
D = math.degrees
R = math.radians

PLACES = [  # name, latitude, longitude (degrees, 3 decimals as the sync format sends them)
    ("Auckland", -36.848, 174.763),
    ("East Tamaki", -36.940, 174.900),
    ("Sydney", -33.868, 151.209),
    ("London", 51.507, -0.128),
    ("New York", 40.713, -74.006),
    ("Singapore", 1.352, 103.820),
    ("Tromso", 69.649, 18.956),
]
DATES = ["2026-03-20", "2026-06-21", "2026-09-23", "2026-11-30", "2026-12-21"]
STEP_MIN = 20
HORIZON = -0.833                      # rise/set altitude of the centre (refraction + semi-diameter)
CROSS_CHECK_LIMIT_DEG = 0.01

# ------------------------------------------------------------------ reference projection (spec)
def facing(lat):
    """The view looks towards the equator: north (0) from the south, south (180) from the north."""
    return 0.0 if lat < 0 else 180.0


def delta(az, lat):
    """Azimuth relative to the facing direction, -180..180; positive = to the viewer's right."""
    return ((az - facing(lat) + 540.0) % 360.0) - 180.0


def vertical(alt, top, h, rad, base):
    apex = top + max(1.35 * rad, 0.2 * h)
    sy = (base - apex) / (90.0 - HORIZON)
    return base - (alt - HORIZON) * sy


def place_rect(az, alt, lat, w, h, rad, left=0.0, top=0.0):
    d = delta(az, lat)
    x = left + w * (0.5 + d / 360.0)
    y = vertical(alt, top, h, rad, top + h + 1.05 * rad)
    return x, y


def place_round(az, alt, lat, w, h, rad, left=0.0, top=0.0):
    d = delta(az, lat)
    cx, cy, rr = left + w / 2.0, top + h / 2.0, min(w, h) / 2.0
    base = cy + 0.6 * rr + 1.05 * rad
    y = vertical(alt, top, h, rad, base)
    half = math.sqrt(max(rr * rr - (y - cy) ** 2, 0.0))
    return cx + d / 180.0 * half, y


def screen_limb(place, chi, q, az, alt, step=0.01):
    """Counter-clockwise-from-up angle, on screen, of the Moon's lit side: the true sky direction
    (chi - q from the zenith, counter-clockwise; right = increasing azimuth) carried through the
    projection by a small step. Returns (phi, rotation) where rotation = chi - phi is what the
    Moon renderer turns its north-up picture by, clockwise."""
    th = R(chi - q)
    c = max(math.cos(R(alt)), 0.01)
    az2 = az + (-math.sin(th)) * step / c          # left in the sky = decreasing azimuth
    alt2 = alt + math.cos(th) * step
    x1, y1 = place(az, alt)
    x2, y2 = place(az2, alt2)
    dx, dy = x2 - x1, y2 - y1
    phi = D(math.atan2(-dx, -dy)) % 360.0
    return phi, (chi - phi) % 360.0


SIZES = [  # name, width, height, kind, sun radius, moon radius (as the scenes draw them)
    ("card", 900, 420, "rect"),
    ("widget", 360, 170, "rect"),
    ("watch", 450, 450, "round"),
]


def radii(w, h):
    return min(w, h) * 0.11, min(w, h) * 0.09


# ------------------------------------------------------------------ astronomy
def ephem_row(lat, lon, t):
    o = ephem.Observer(); o.lat = str(lat); o.lon = str(lon); o.elevation = 0; o.pressure = 0
    o.date = ephem.Date(t.replace(tzinfo=None))
    s, m = ephem.Sun(o), ephem.Moon(o)
    a0, d0, a, dd = float(s.ra), float(s.dec), float(m.ra), float(m.dec)
    chi = D(math.atan2(math.cos(d0) * math.sin(a0 - a),
                       math.sin(d0) * math.cos(dd) - math.cos(d0) * math.sin(dd) * math.cos(a0 - a))) % 360
    H = float(o.sidereal_time()) - a
    q = D(math.atan2(math.sin(H), math.tan(R(lat)) * math.cos(dd) - math.sin(dd) * math.cos(H))) % 360
    return dict(sunAz=D(s.az), sunAlt=D(s.alt), moonAz=D(m.az), moonAlt=D(m.alt), brightLimb=chi,
                parallactic=q, illumination=m.phase / 100.0)


def astropy_check(lat, lon, times):
    loc = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=0 * u.m)
    tt = Time(times)
    fr = AltAz(obstime=tt, location=loc, pressure=0)
    s = get_body("sun", tt, loc).transform_to(fr)
    m = get_body("moon", tt, loc).transform_to(fr)
    return s.az.deg, s.alt.deg, m.az.deg, m.alt.deg


def r6(v): return round(float(v), 6)


def r5(v): return round(float(v), 5)


def main(out):
    rows, worst = [], dict(sunAlt=0, sunAz=0, moonAlt=0, moonAz=0)
    for pi, (name, lat, lon) in enumerate(PLACES):
        times = []
        for day in DATES:
            t0 = dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc)
            times += [t0 + dt.timedelta(minutes=STEP_MIN * k) for k in range(24 * 60 // STEP_MIN)]
        saz, salt, maz, malt = astropy_check(lat, lon, [t.replace(tzinfo=None) for t in times])
        for i, t in enumerate(times):
            e = ephem_row(lat, lon, t)
            # cross-check, measured on the sky (azimuth difference scaled by cos(altitude))
            worst["sunAlt"] = max(worst["sunAlt"], abs(e["sunAlt"] - salt[i]))
            worst["moonAlt"] = max(worst["moonAlt"], abs(e["moonAlt"] - malt[i]))
            worst["sunAz"] = max(worst["sunAz"], abs((e["sunAz"] - saz[i] + 180) % 360 - 180) * math.cos(R(salt[i])))
            worst["moonAz"] = max(worst["moonAz"], abs((e["moonAz"] - maz[i] + 180) % 360 - 180) * math.cos(R(malt[i])))
            row = dict(p=pi, utcMs=int(t.timestamp() * 1000), **{k: r5(v) for k, v in e.items()})
            rows.append(row)
    bad = {k: v for k, v in worst.items() if v > CROSS_CHECK_LIMIT_DEG}
    if bad:
        sys.exit(f"PyEphem and Astropy disagree by more than {CROSS_CHECK_LIMIT_DEG} deg: {bad}")

    # Expected placement and Moon turn: every third row (each hour), each size, bodies above the horizon.
    placement, limb = [], []
    for idx, row in enumerate(rows):
        if idx % 3:
            continue
        for size, w, h, kind in SIZES:
            rs, rm = radii(w, h)
            fn = place_rect if kind == "rect" else place_round
            for body, rad in (("sun", rs), ("moon", rm)):
                az, alt = row[body + "Az"], row[body + "Alt"]
                if alt <= HORIZON:
                    continue
                lat = PLACES[row["p"]][1]
                x, y = fn(az, alt, lat, w, h, rad)
                placement.append(dict(row=idx, size=size, body=body, x=round(x, 4), y=round(y, 4)))
            if row["moonAlt"] > HORIZON and 0.03 <= row["illumination"] <= 0.97 and row["moonAlt"] < 85:
                pl = (lambda a, b, w=w, h=h, rm=rm, lat=PLACES[row["p"]][1]: fn(a, b, lat, w, h, rm))
                phi, rot = screen_limb(pl, row["brightLimb"], row["parallactic"], row["moonAz"], row["moonAlt"])
                limb.append(dict(row=idx, size=size, screenAngle=round(phi, 4), rotation=round(rot, 4)))

    doc = dict(
        about="RBSB-Weather shared sky reference. Spec: docs/SKY_PROJECTION.md. Created By Shane BlackbuRn",
        generator=f"make_sky_reference.py with PyEphem {ephem.__version__}, cross-checked with Astropy {astropy.__version__}",
        conventions=dict(
            azimuth="degrees from north through east",
            altitude="topocentric, geometric (no refraction), degrees",
            brightLimb="position angle of the Moon's bright limb from celestial north through east (topocentric)",
            parallactic="parallactic angle q (topocentric); the lit side seen from the ground is chi - q from the zenith, counter-clockwise",
            illumination="lit fraction 0..1",
            horizon=HORIZON,
            sizes={s[0]: dict(width=s[1], height=s[2], kind=s[3], sunRadius=radii(s[1], s[2])[0], moonRadius=radii(s[1], s[2])[1]) for s in SIZES},
            placement="x, y in pixels from the top-left of the scene",
            limb="screenAngle: lit side on screen, degrees counter-clockwise from up; rotation: clockwise turn for the north-up Moon picture",
        ),
        crossCheckWorstDeg={k: round(float(v), 5) for k, v in worst.items()},
        places=[dict(name=n, lat=a, lon=b) for n, a, b in PLACES], rowPlace="p: index into places", dates=DATES, stepMinutes=STEP_MIN,
        rows=rows, placement=placement, limb=limb,
    )
    with open(out, "w") as f:
        json.dump(doc, f, separators=(",", ":"))
        f.write("\n")
    print(f"{len(rows)} rows, {len(placement)} placements, {len(limb)} Moon turns; Astropy cross-check worst {doc['crossCheckWorstDeg']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sky_reference.json")
