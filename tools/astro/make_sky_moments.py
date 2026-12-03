#!/usr/bin/env python3
"""Fixed moments for the before/after sky pictures (sky_moments.json): each test place at sunrise
+ 40 min, solar noon, sunset - 40 min and 23:00 on both solstices (Tromso: midnight, 06:00, noon,
18:00 in polar day and night), plus Shane's screenshot moment. Each moment carries what a
weather provider would send for it (local time, that day's sunrise and sunset), so the earlier
code can be pictured fairly too. PyEphem 4.2.1. Created By Shane BlackbuRn
"""
import datetime as dt
import json
import sys
from zoneinfo import ZoneInfo

import ephem

PLACES = [("Auckland", -36.848, 174.763, "Pacific/Auckland"), ("Sydney", -33.868, 151.209, "Australia/Sydney"),
          ("London", 51.507, -0.128, "Europe/London"), ("New York", 40.713, -74.006, "America/New_York"),
          ("Singapore", 1.352, 103.820, "Asia/Singapore"), ("Tromso", 69.649, 18.956, "Europe/Oslo")]
EXTRA = [("East Tamaki", -36.940, 174.900, "Pacific/Auckland", "2026-11-30T07:41", "screenshot"),
         ("Singapore", 1.352, 103.820, "Asia/Singapore", "2026-11-30T07:47", "moon-overhead")]


def obs(lat, lon):
    o = ephem.Observer(); o.lat = str(lat); o.lon = str(lon); o.pressure = 0; o.horizon = "-0:50"
    return o


def utc(t): return ephem.Date(t.astimezone(dt.timezone.utc).replace(tzinfo=None))


def local(d, tz): return d.datetime().replace(tzinfo=dt.timezone.utc).astimezone(tz)


def sun_times(lat, lon, tz, day):
    o = obs(lat, lon); o.date = utc(dt.datetime.combine(day, dt.time(0), tz))
    try:
        r = local(o.next_rising(ephem.Sun()), tz); s = local(o.next_setting(ephem.Sun()), tz)
        return (r, s) if r.date() == day and s.date() == day else (None, None)
    except (ephem.AlwaysUpError, ephem.NeverUpError):
        return None, None


def moment(name, lat, lon, tzname, t, label):
    tz = ZoneInfo(tzname)
    r, s = sun_times(lat, lon, tz, t.date())
    o = obs(lat, lon); o.date = utc(t)
    is_day = float(ephem.Sun(o).alt) > -0.833 * 3.141592653589793 / 180
    return dict(isDay=is_day, name=name, lat=lat, lon=lon, tz=tzname, label=label, utcMs=int(t.timestamp() * 1000),
                local=t.strftime("%Y-%m-%dT%H:%M"), date=t.date().isoformat(),
                sunrise=r.strftime("%Y-%m-%dT%H:%M") if r else None, sunset=s.strftime("%Y-%m-%dT%H:%M") if s else None)


def main(out):
    moments = []
    for name, lat, lon, tzname in PLACES:
        tz = ZoneInfo(tzname)
        for day in (dt.date(2026, 6, 21), dt.date(2026, 12, 21)):
            o = obs(lat, lon); o.date = utc(dt.datetime.combine(day, dt.time(0), tz))
            noon = local(o.next_transit(ephem.Sun()), tz).replace(second=0, microsecond=0)
            r, s = sun_times(lat, lon, tz, day)
            if r and s:
                picks = [("sunrise", r + dt.timedelta(minutes=40)), ("midday", noon), ("sunset", s - dt.timedelta(minutes=40)),
                         ("night", dt.datetime.combine(day, dt.time(23), tz))]
            else:
                picks = [("midday", noon), ("midnight", noon - dt.timedelta(hours=12)),
                         ("0600", dt.datetime.combine(day, dt.time(6), tz)), ("1800", dt.datetime.combine(day, dt.time(18), tz))]
            for label, t in picks:
                moments.append(moment(name, lat, lon, tzname, t.replace(second=0, microsecond=0), label))
    for name, lat, lon, tzname, t, label in EXTRA:
        moments.append(moment(name, lat, lon, tzname, dt.datetime.fromisoformat(t).replace(tzinfo=ZoneInfo(tzname)), label))
    with open(out, "w") as f:
        json.dump(dict(about="Moments for the before/after sky pictures. Created By Shane BlackbuRn",
                       generator=f"make_sky_moments.py, PyEphem {ephem.__version__}", moments=moments), f, indent=1)
        f.write("\n")
    print(len(moments), "moments")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sky_moments.json")
