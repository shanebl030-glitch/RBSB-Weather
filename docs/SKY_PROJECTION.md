# How the Sun and Moon are placed in the animated sky

RBSB-Weather Desktop, Android (app and home-screen widget) and Galaxy Watch all draw the Sun and Moon with the method below. This file is identical in all three repositories. Created By Shane BlackbuRn

Approved by Shane on 2 Dec 2026, after the Sun and Moon investigation. It replaces the earlier fixed arc, which always rose bottom-left and set bottom-right.

## In one paragraph

The sky is a view of the real sky from the selected place, looking towards the equator:
- **Southern Hemisphere:** looking north.
- **Northern Hemisphere:** looking south.

The view covers the whole horizon (360°) across the width of the scene:
- A body's compass direction (azimuth) sets how far left or right it is. Height above the horizon (altitude) sets how high it is.
- Seen from the south, the Sun and Moon rise on the right and set on the left; from the north, the reverse. Nothing is mirrored by hemisphere: the direction of travel, the seasons and polar day and night all come from the real positions.

## 1. Astronomy

Positions are worked out on the device from the place's latitude and longitude and the exact instant shown: live, in forecast playback, or in a widget frame. No web service is used.

| Quantity | Method | Source |
|---|---|---|
| Sun right ascension and declination | Meeus ch. 25, low-precision series | Meeus, *Astronomical Algorithms*, 2nd ed. |
| Moon right ascension, declination and distance | Meeus ch. 47, main periodic terms | as above |
| Sidereal time | Mean sidereal time, Meeus eq. 12.4 | as above |
| Moon seen from the ground (topocentric) | Parallax in right ascension and declination, Meeus ch. 40, observer at sea level | as above |
| Azimuth, altitude | Meeus eq. 13.5 and 13.6; azimuth from north through east | as above |
| Bright limb | Position angle of the Moon's bright limb, Meeus eq. 48.5, using the topocentric Moon | as above |
| Parallactic angle q | Meeus eq. 14.1, using the topocentric Moon | as above |
| Phase angle, illumination | Meeus ch. 48 (geocentric; the topocentric difference is under 0.1%) | as above |

**Altitudes are geometric (no refraction).** A body counts as risen when its centre's geometric altitude is above **h0 = −0.833°**. That allows for refraction at the horizon (0.57°) and the body's radius (about 0.26°), the standard almanac definition, so drawn rise and set agree with published sunrise, sunset, moonrise and moonset times.

**Update rate.** Positions are calculated at most once per second of the scene clock and reused within that second. At their fastest the Sun and Moon move about 0.004° a second, far below a pixel. Playback jumps the clock, so each new playback moment is calculated directly.

## 2. Facing direction

```
F = 0°   (north) when latitude < 0
F = 180° (south) when latitude ≥ 0
Δ = ((A − F + 540) mod 360) − 180        Δ in [−180°, 180°), positive = to the viewer's right
```

Increasing azimuth is always to the viewer's right, whichever way they face.

## 3. Placement on a rectangular scene (Desktop, Android app, widget)

For a scene `left, top, w, h` and a drawn body of radius `rad` pixels (Sun: 0.11 × min(w, h); Moon: 0.09 × min(w, h)):

```
x    = left + w × (0.5 + Δ / 360)
base = top + h + 1.05 × rad                 centre's height at h0: the disc is just hidden
apex = top + max(1.35 × rad, 0.2 × h)       centre's height at the zenith
sy   = (base − apex) / (90 − h0)            pixels per degree of altitude
y    = base − (a − h0) × sy
```

- The body is drawn only while `a > h0`.
- **Why the 1.05 × rad offset:** the drawn discs are much larger than the real Sun and Moon (one disc is about 10° of altitude tall on a phone card). The offset makes the drawn disc start to clear the horizon at the real rise time and vanish at the real set time.
- **Projection type:** equirectangular (cylindrical) in azimuth, linear in altitude.

## 4. Placement on a round screen (Galaxy Watch)

For a round sky of centre `(cx, cy)` and radius `R = min(w, h) / 2`:

```
base = cy + 0.6 × R + 1.05 × rad            the horizon sits 80% of the way down the circle
apex = top + max(1.35 × rad, 0.2 × h)
y    = base − (a − h0) × (base − apex) / (90 − h0)
half = sqrt(R² − (y − cy)²)                  half the circle's width at that height
x    = cx + (Δ / 180) × half
```

The horizontal scale follows the circle's width at each height. Due east and due west at the horizon sit halfway out to the round edge, and the point behind you is on the round edge itself.

## 5. Boundaries and distortions

| Where | What happens | How it is handled |
|---|---|---|
| **Behind you** (Δ = ±180°): south from the Southern Hemisphere, north from the Northern | The panorama's two ends meet there. A body crossing it leaves one side and comes back on the other, as on a cylinder. | While the body's disc overlaps the seam (centre within 1.05 × rad of it), a copy is drawn at the other end (`x ± w` on rectangles; mirrored across the circle at the same height on the Watch). The copy fades in with the overlap and is fully drawn when the centre is on the seam, so the body slides off one edge and onto the other with no jump, and its glow never shows at the far side while the disc is clear of the seam. Only needed for midnight Sun, high-latitude Moons and similar. |
| **Near the zenith** (altitude above about 88°) | Azimuth changes very fast for a body passing almost overhead (tropics). Near the top the panorama stretches sideways, as every full-horizon picture of the sky must. | The motion is continuous; the body glides across the top. At Singapore at the equinox the Sun crosses half the width in under a minute around noon. This is real geometry, documented, and tested for continuity. |
| **Just below the horizon** | The disc is partly hidden between h0 and h0 + 2 × rad / sy, the drawn-size allowance in section 3. | As in section 3. |
| **The equator** | The facing direction changes over at latitude 0 (Singapore, 1.35° N, faces south). Two places either side of the equator are mirror views of each other. | By design. The changeover happens when the place changes, never while watching one place. |
| **Distortion** | Horizontal distances are stretched by 1 / cos(altitude) compared with the sky, and the horizontal and vertical scales differ with the scene's shape. Great circles (such as the path of sunlight from the Sun to the Moon) are drawn as curves. | The Moon is turned through the same projection (section 6), so its lit side stays true to the drawing. |

## 6. The Moon's lit side (Option A, approved)

The Moon is drawn lit as it genuinely appears in the sky. Seen from the ground, the lit side points `θ = χ − q` counter-clockwise from the zenith, where χ is the bright limb and q the parallactic angle. That is the direction sunlight arrives from, along the great circle from the Sun, whether the Sun is up or below the horizon.

On screen the same direction is carried through the projection. Take the Moon's position and a point 0.01° away in direction θ, place both with sections 3 and 4, and measure the screen direction between them:

```
step east = −sin θ × 0.01 / max(cos a, 0.01)     degrees of azimuth
step up   =  cos θ × 0.01                        degrees of altitude
φ = screen direction of the step, counter-clockwise from up
rotation for the Moon picture = (χ − φ) mod 360  (clockwise turn of the north-up picture)
```

The renderer draws its north-up picture (east to the left) with the lit side at χ and turns it clockwise by `rotation`, so the lit side lands at φ.

- The lit side follows the drawn path of sunlight at the Moon. It need not point along a straight line to the drawn Sun: the great circle curves, as in the real sky (the "Moon tilt illusion").
- The Moon tab and the Moon screens are unchanged: there the Moon is shown alone, turned by the parallactic angle q.
- The NASA textures, relief and lighting are unchanged.

## 7. Daylight, twilight and the Sun's colour

These come from the Sun's real altitude `a` (degrees), so they are right at every latitude, including polar day and night:

```
daylight = clamp(0.5 + (a − h0) / 12, 0, 1)      0 = night, 1 = day; 0.5 at sunrise/sunset
twilight = max(0, 1 − |a − h0| / 6)              dawn/dusk glow, strongest at sunrise/sunset
warmth   = max(twilight, clamp(1 − (a − h0) / 25, 0, 1))   the Sun's orange tint, low in the sky
```

The ramps keep the look of the earlier ±40-minute time windows at mid-latitudes. The sunrise and sunset times shown as text still come from the forecast provider.

## 8. Cloud, rain and snow drift

The wind blows towards `(direction from) + 180°`. Its east-west part becomes left-right drift on screen with the same facing as the sky:

```
east  = −sin(direction from)                    +1 = blowing towards the east
right = east × (+1 facing north, −1 facing south)
```

A wind from the west moves clouds to the right from the Southern Hemisphere (east is on the right) and to the left from the Northern (east is on the left).
- The existing minimum drift and speed curves are unchanged.
- Winds straight from the north or south still drift slowly, so clouds never stand still.

## 9. Forecast playback

The scene clock during playback is the real instant plus the playback offset. The Sun and Moon are calculated for that instant, so playback shows the true sky at that moment: on later days too, with that day's Moon phase. Each platform's tests check that playback at offset `s` places the bodies exactly where the live sky will be `s` seconds later.

## 10. The shared reference

`sky_reference.json` is identical in every repository:
- **Size:** 2,520 moments (6 test places plus East Tāmaki; 20 Mar, 21 Jun, 23 Sep, 30 Nov and 21 Dec 2026; every 20 minutes).
- **Values per moment:** Sun and Moon azimuth and altitude, bright limb, parallactic angle and illumination.
- **Expected results:** 2,553 placements and 1,137 Moon turns, from the reference implementation of sections 2 to 6.

**Generation:**
- Made with `make_sky_reference.py` (in each repository) using PyEphem 4.2.1.
- Every row is cross-checked against Astropy 8.0.3; the script refuses to write the file if they differ by more than 0.01°.
- Measured agreement: Sun 0.0004°, Moon 0.0025°.

Each repository checks the file's SHA-256: `1abc7060a50df218741ba5898f1a8fb59cdab86c88a329e2d12852ce257c8041`.

Regenerate (only when this spec changes, then update the SHA-256 everywhere):

```
pip install ephem==4.2.1 astropy==8.0.3
python3 make_sky_reference.py sky_reference.json
```

Measured accuracy of each app's own calculations against this file is recorded in that repository's test report.
