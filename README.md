# RBSB-Weather 2.5.3

<img src="packaging/icons/rbsb-weather-256.png" alt="RBSB-Weather icon" width="128">

*Formerly **WeatherDesk**. Renamed in 2.0.0 because "WeatherDesk" is used by many
other apps; nothing else changed, and your settings come with you (see
[Coming from WeatherDesk](#coming-from-weatherdesk)).*

A desktop weather app for Linux: made on Linux Mint, for Debian- and
Ubuntu-based distributions (Ubuntu 24.04 or newer, or the equivalent).
It shows current conditions, a 24-hour chart, a 7-day forecast, and the
temperature in your system tray. It uses the free Open-Meteo service, with
MET Norway (yr.no) as an automatic backup, so you don't need an account or an
API key. If you like, Settings → Weather Providers adds OpenWeather,
WeatherAPI.com, Visual Crossing, Tomorrow.io or Weather Underground (with a
personal weather station key) using your own API key, as the primary provider
or as backups.

**Created By Shane BlackbuRn**

**Designed and Created By Shane BlackbuRn** · **Coded By Claude AI**

*Shane's design and Claude's coding.* Every feature started as Shane's idea and
design; Claude (Anthropic's AI) wrote the code and the tests to his spec.

![Forecast playback: the next 24 hours of weather played in RBSB-Weather's animated sky](docs/media/rbsb-weather-playback.gif)

*Forecast playback: press play and the next 24 hours run in the animated sky
(afternoon showers and a thunderstorm, a clear night with stars and the Moon,
dawn fog, then sunshine). Recorded from RBSB-Weather itself with sample forecast
data.*

More pictures are in [Screenshots](#screenshots) below.

## Support

☕ If you enjoy this app, consider buying me a coffee for NZ$1.47: [Buy me a coffee with PayPal](https://www.paypal.com/cgi-bin/webscr?cmd=_xclick&business=M4EDN77T6EEPJ&item_name=Coffee+for+RBSB-Weather&amount=1.47&currency_code=NZD)

RBSB-Weather is free and stays free. The same link is in the app under
**Help → Buy Me a Coffee…** and **Help → About**.

## Features

* Search for any city or town worldwide; save up to 50 locations and reorder them.
* Current conditions: temperature, feels-like, humidity, wind and direction,
  gusts, pressure, cloud cover, precipitation, UV index, and sunrise/sunset.
* An animated, realistic sky: the sky colour follows the Sun, the sun and
  moon are where they really are in that place's sky (looking towards the
  equator, the whole horizon across the card: they rise on the right in the
  Southern Hemisphere and on the left in the Northern), the moon shows its
  real phase lit on its real side (and is visible by day whenever it's really
  up), clouds drift with the wind, and there's rain, snow, fog and lightning.
  How it's drawn: [docs/SKY_PROJECTION.md](docs/SKY_PROJECTION.md).
* A mini forecast of 1–7 days, with animated icons, high/low and rain chance,
  in the bottom-right of the animated sky. It adapts to the space and stays
  put, with the setting sun or moon passing behind it.
* A floating desktop widget with the same animated sky, the temperature,
  when it was last updated, and which weather provider it came from.
* A Moon tab with a high-resolution picture of the current phase (correct
  for your hemisphere), moonrise and moonset, upcoming phases, and the next
  7 days. It's calculated on your computer, so it works offline, and you can
  save the moon as a 2048 px image.
* Earth Flat and Earth Globe tabs with the live day/night Earth, as a map or
  as a globe you can drag to spin. Each saved location shows its local time,
  whether it's day, twilight or night there, its temperature and an animated
  weather icon. Click a marker to select that place; the globe turns to face it.
  The globe zooms (wheel, +/−), and the real Sun, Moon (with its phase) and
  stars sit behind it, moving as it turns.
* A Wind tab: the weather over the whole world on a globe, with layers for
  wind speed, temperature, and rain & snow, moving streaks that follow the
  wind, coastlines, and everything at a point when you hover. From NOAA's free
  GFS forecast, updated every 3 hours.
* Live satellite clouds on both Earth tabs, updated every 3 hours: white over
  the day side, hiding city lights at night.
* A 24-hour chart of temperature with the chance of precipitation.
* A 7-day forecast with high/low temperature, rain chance and amount, and wind.
* °C/°F, km/h · m/s · mph · knots, mm/inches, and a 12- or 24-hour clock.
  Switching is instant.
* Auto-refresh every 10–120 minutes, or turned off.
* Forecast playback: play or scrub the next 24 hours in the animated sky,
  with that hour's weather, Sun and Moon.
* Every saved location updates when RBSB-Weather starts (including at login),
  one at a time, with retries if the network isn't up yet after a boot.
* A tray icon showing the live temperature, with optional close-to-tray and
  start at login.
* Offline fallback: the last forecast for each location is saved and shown,
  clearly labelled, when there's no internet.
* Single instance: launching it a second time brings the existing window forward.
* Official severe weather warnings for your saved places (2.4): MetService in
  New Zealand, the US National Weather Service, MET Norway and MeteoAlarm
  for most of Europe. They show as a coloured banner in the sky, badges in
  Saved locations, a Warnings tab with the full text, shaded hours on the
  chart, tags on the 7-day forecast, a line on the desktop widget, a dot on
  the tray temperature and a desktop notification. You can also set your own
  limits (wind gusts, rain, heat, frost, snow, thunderstorms), which are
  clearly marked as not official.
* Earthquakes on the Earth tabs (2.5): recent quakes worldwide (USGS) and in
  New Zealand (GeoNet), sized by magnitude and coloured by age, with pulsing
  rings for the last hour. Click one for its details. Get notified of a quake
  near your places, or a major one anywhere.
* Checks for updates once a day (Settings to turn it off; Help → Check for
  Updates to check now). A new version is downloaded, checked against its
  checksum and opened in your package installer; nothing installs without you.
* After an update is installed, a copy that's still open says
  "⬆ RBSB-Weather x.y.z was installed: click to restart" in its status bar.
* The in-app User Guide is under Help → User Guide (F1).

## Screenshots

Taken from the real app with `tools/make_screenshots.py`. The forecasts, warnings and quakes are
sample data (the build machine can't reach the weather services), but the
sky, Sun, Moon and day/night are the real ones for when they were taken, and
the Wind tab shows a real NOAA GFS forecast saved for the tests.

![Auckland on a partly cloudy evening](docs/media/screenshots/01-forecast-auckland.png)

*The main window: Auckland on a partly cloudy evening around sunset, with the current conditions, the mini forecast in the sky, the 24-hour chart and the 7-day forecast.*

![London before sunrise](docs/media/screenshots/02-night-london.png)

*London just before sunrise: the dawn sky, with the Moon in its real phase and position.*

![Tokyo in the rain](docs/media/screenshots/03-rain-tokyo.png)

*Tokyo late in the afternoon, in the rain.*

![New York in the snow](docs/media/screenshots/04-snow-new-york.png)

*New York in the middle of the night, in the snow.*

![Forecast playback](docs/media/screenshots/05-playback.png)

*Forecast playback: the slider shows the sky and weather five hours ahead (an overcast night in Auckland).*

![The Moon tab](docs/media/screenshots/06-moon.png)

*The Moon tab: the current phase, moonrise and moonset, upcoming phases and the next 7 days.*

![The Earth Flat tab](docs/media/screenshots/07-earth-flat.png)

*Earth Flat: day and night right now, with each saved place's local time and weather.*

![The Earth Globe tab](docs/media/screenshots/08-earth-globe.png)

*Earth Globe: drag to spin, with the real Sun, Moon and stars behind it.*

![The Wind tab: wind](docs/media/screenshots/09-wind.png)

*The Wind tab: wind speed around the world, with moving streaks that follow the wind.*

![The Wind tab: temperature](docs/media/screenshots/10-temperature.png)

*The Wind tab's temperature layer.*

![The Wind tab: rain and snow](docs/media/screenshots/11-rain.png)

*The Wind tab's rain & snow layer.*

![The desktop widget](docs/media/screenshots/12-desktop-widget.png)

*The floating desktop widget, with the weather provider under the place name.*

![Settings → Weather Providers](docs/media/screenshots/13-weather-providers.png)

*Settings → Weather Providers: choose the primary provider and backups.*

![The update window](docs/media/screenshots/14-update-available.png)

*The update window (Help → Check for Updates), shown here with an example release.*
## Install

![An orange heavy rain warning in the sky banner](docs/media/screenshots/15-warning-banner.png)

*Weather warnings (2.4): the banner across the sky, badges in Saved locations, the warning hours shaded on the chart and the days tagged in the 7-day forecast. Sample warning.*

![The Warnings tab](docs/media/screenshots/16-warnings-tab.png)

*The Warnings tab: the warning in full, with RBSB-Weather's own forecast for the same hours.*

![Settings → Weather Alerts](docs/media/screenshots/17-weather-alerts-settings.png)

*Settings → Weather Alerts: who covers each place, levels, your own limits and how to be told.*

![The desktop widget with a warning](docs/media/screenshots/18-widget-warning.png)

*The desktop widget with a warning. Click it for the full warning.*

![Earthquakes on the Earth Globe](docs/media/screenshots/19-earthquakes-globe.png)

*Earthquakes (2.5) on the Earth Globe: red for the last hour, with pulsing rings; click one for its card. Sample quakes.*

![Earthquakes on the Earth Flat map](docs/media/screenshots/20-earthquakes-map.png)

*The same on Earth Flat, with the card for a large undersea quake.*

```bash
sudo apt install ./rbsb-weather_2.5.3_all.deb
```

`apt` pulls in `python3-pyqt6` automatically. Launch **RBSB-Weather** from the
menu (it's under Accessories), or run `rbsb-weather` from a terminal.

To verify the download first:

```bash
sha256sum -c SHA256SUMS
```

## Update

From 2.1.0 the app tells you when there's a newer version and can download it
for you (Help → Check for Updates). Or install the newer .deb the same way as
above. Your settings and saved forecasts in `~/.config/rbsb-weather` and
`~/.cache/rbsb-weather` are kept, and so are API keys (in the keyring, or
`~/.config/rbsb-weather/keys.json`).

Then open RBSB-Weather: if an older copy is still running (for example in the
tray), it closes itself cleanly and the new version takes over (from 1.1.1 on
this is automatic; before that you had to quit the old copy first). From 2.3.1,
a copy that's already open notices the new version within half a minute and
offers "⬆ RBSB-Weather x.y.z was installed: click to restart" in its status
bar.

## Coming from WeatherDesk

Install RBSB-Weather (2.0.0 or later) as above. It replaces the old `weatherdesk` package
(apt removes it for you) and the first time RBSB-Weather starts it carries over:

* settings and saved locations (`~/.config/weatherdesk` → `~/.config/rbsb-weather`)
* saved forecasts (`~/.cache/weatherdesk` → `~/.cache/rbsb-weather`)
* API keys, whether they're in the system keyring or in `keys.json`
* "Start at login", if you had it on
* a WeatherDesk that's still running in the tray closes itself and RBSB-Weather
  takes over

Everything is copied, not moved: the old folders are left as they were, so you
can go back to a WeatherDesk package if you want to. The `weatherdesk` command
still works (it starts RBSB-Weather), and searching the menu for "weatherdesk"
still finds it. Once you're happy, you can delete the old folders:
`rm -rf ~/.config/weatherdesk ~/.cache/weatherdesk`.

To go back to WeatherDesk: `sudo apt install ./weatherdesk_1.18.0_all.deb` (this
removes rbsb-weather). Your WeatherDesk settings are as they were before the
upgrade; changes made in RBSB-Weather since then stay in RBSB-Weather's folder.
If you use "Start at login", turn it on again in WeatherDesk.

## Roll back / uninstall

```bash
sudo apt install ./rbsb-weather_<older-version>_all.deb   # roll back
sudo apt remove rbsb-weather                                # uninstall
rm -rf ~/.config/rbsb-weather ~/.cache/rbsb-weather          # optional: remove your data
rm -f ~/.config/autostart/rbsb-weather.desktop              # if "Start at login" was on
```

Rolling back keeps your locations, units and API keys. Versions before 1.13
don't know about weather providers, so if you run one, the provider order and
Weather Underground Station ID go back to the defaults; set them again after
upgrading. From 1.15.0 on, settings a newer version added are kept.

## Run from source

```bash
sudo apt install python3-pyqt6
python3 -m rbsb_weather            # from the project folder
```

Options: `--minimized` starts in the tray, `--verbose` turns on debug
logging, and `--version` prints the version.

## Tests

```bash
./run_tests.sh
```

The tests run fully offline against local fake weather servers. They
cover parsing for all seven providers (including damaged and hostile replies),
fallback and recovery, API-key safety, network error paths, settings and cache
safety, complete GUI workflows, packaging, and stress, leak and soak checks.
They don't contact the real weather services, so they show that RBSB-Weather
handles each service's documented format, not that the live service still
sends it. The full log is written to
`test-results.log`. See `TEST_REPORT.md` for the latest results.

## Build the package

```bash
./build_deb.sh     # -> dist/rbsb-weather_<ver>_all.deb, source tar.gz, SHA256SUMS
```

## Project layout

| Path | Purpose |
|---|---|
| `rbsb_weather/api.py` | Open-Meteo client, response parsing, retries and the automatic backup (standard library only) |
| `rbsb_weather/metno.py` | MET Norway client: the second weather source |
| `rbsb_weather/providers/` | Weather providers: one module per service, the registry, the common-format normaliser and the ProviderManager (fallback chain, recovery, quota guards, status) |
| `rbsb_weather/providers_dialog.py` | Settings → Weather Providers |
| `rbsb_weather/keystore.py` | API key storage (system keyring or a 0600 file) and log redaction |
| `rbsb_weather/sun.py` | Sunrise/sunset, day/night and "feels like" for providers that don't supply them |
| `rbsb_weather/storage.py` | Settings and forecast cache (atomic JSON writes) |
| `rbsb_weather/workers.py` | Background network threads |
| `rbsb_weather/main_window.py` | The main window, tray, and menus |
| `rbsb_weather/widgets.py` | 24-hour chart and tray icon drawing |
| `rbsb_weather/scene.py` | Animated weather scenes, icons, and the shared animation clock |
| `rbsb_weather/desktop_widget.py` | Floating desktop widget |
| `rbsb_weather/moon.py` | Moon phase, illumination, rise/set (Meeus) |
| `rbsb_weather/moon_render.py`, `moon_panel.py` | Moon images and the Moon tab |
| `tools/make_moon_texture_nasa.py` | Build moon images from NASA's CGI Moon Kit |
| `tools/make_moon_texture.py` | Generated fallback moon images |
| `rbsb_weather/earth.py`, `earth_panel.py` | Sun position, day/night map blending, Earth Flat tab |
| `rbsb_weather/clouds.py` | Live cloud map download, cache and blending |
| `rbsb_weather/forecast_strip.py` | The mini forecast in the sky: adaptive layout, keeping clear of text and the Sun/Moon, drawing |
| `rbsb_weather/sky.py` | Sun, Moon and stars behind the globe (positions, Moon orientation) |
| `rbsb_weather/globe.py`, `globe_panel.py` | Globe projection and drawing (numpy or pure Python), Earth Globe tab |
| `rbsb_weather/net.py` | Fast IPv4/IPv6 connection racing |
| `rbsb_weather/diagnostics.py` | Help → Test connection |
| `rbsb_weather/wind.py`, `wind_panel.py` | The Wind tab: NOAA GFS download (NOMADS, or NOAA's copy on AWS), cache, the globe with the wind, temperature and rain & snow layers and moving streaks |
| `rbsb_weather/grib2.py` | A small GRIB2 reader for the GFS wind, temperature and rain (checked against ecCodes) |
| `rbsb_weather/alerts.py` | Weather warnings: reading each service's warnings (CAP, GeoJSON), matching them to places, levels, your own limits, the saved state |
| `rbsb_weather/alerts_ui.py`, `alerts_panel.py`, `alerts_dialog.py` | Warnings in the window: banner, badges, the Warnings tab, notifications, Settings → Weather Alerts |
| `rbsb_weather/quakes.py`, `quakes_view.py`, `quakes_ui.py` | Earthquakes: USGS and GeoNet feeds, the dots and card on the Earth tabs, notifications, Settings → Earthquakes |
| `rbsb_weather/updates.py`, `update_dialog.py` | Check for updates: GitHub's latest release, verified download, the update window |
| `rbsb_weather/migrate.py` | Carrying a WeatherDesk user's settings, keys and login entry over to RBSB-Weather (2.0.0) |
| `rbsb_weather/units.py`, `weather_codes.py` | Unit conversion and weather descriptions |
| `tools/make_screenshots.py` | Takes the README screenshots from the real app, with sample data |
| `tests/` | Test suite and fake server |
| `packaging/` | Launcher, .desktop file, and Shane's icon (`packaging/icons/`, every standard size, plus the original artwork) |

## Adding a weather provider

1. Create `rbsb_weather/providers/<name>.py` with a class derived from
   `Provider` and decorated with `@register`:
   * `info = ProviderInfo(...)`: id, name, whether it needs a key, website,
     credit, coverage, forecast days, hourly, limits, the features it supplies,
     sign-up and documentation links, and `min_interval_s` if its free
     allowance is small;
   * `default_base_url()`;
   * `_fetch(location, days)`: request the data (the key is `self.api_key`),
     convert it to a `Forecast`: WMO weather codes, °C, km/h, mm, hPa, %, and
     local times as `YYYY-MM-DDTHH:MM`. Leave anything the service doesn't
     supply as `None`;
   * optionally `_error_reason(body)` and `usage()`.
2. Import the module in `rbsb_weather/providers/__init__.py`.
3. Add its documented response shape to `tests/provider_fixtures.py` and its
   tests to `tests/test_providers.py`.

The normaliser, fallback, key storage, Settings dialog, connection test and
the rest of the app need no changes.

## Data and privacy

The app sends only the search text and the coordinates of your saved
locations to Open-Meteo, and the coordinates to MET Norway or any other
provider when it's used (as the primary or a backup, chosen in Settings →
Weather Providers). API keys you add are sent only to their own provider and
are stored in the system keyring or a private file, never in the settings,
logs or reports. While an Earth tab is open with **Live clouds** on,
it also downloads the global cloud map from clouds.matteason.co.uk (at most
once an hour; nothing about you or your locations is sent). While the Wind
tab is open it downloads the world wind from NOAA (nomads.ncep.noaa.gov, or
NOAA's copy on Amazon) at most every 3 hours; again, nothing about you is
sent. Weather warnings (2.4) are checked every 15 minutes by default: the
whole New Zealand (MetService) or country (MeteoAlarm) warning feed is
downloaded and matched on your computer, while the US National Weather
Service and MET Norway are asked for the warnings at a saved place's
coordinates. Earthquakes (2.5) are checked every 5 minutes by default: the same
USGS and GeoNet feeds are downloaded whoever asks, and distances to your places
are worked out on your computer. There's no
tracking or analytics. Weather data
comes from [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0) and
[MET Norway](https://api.met.no/) (CC BY 4.0). Earth maps
come from [Solar System Scope](https://www.solarsystemscope.com/textures/)
(CC BY 4.0). Moon imagery comes from NASA's Scientific Visualization Studio
(public domain). Live clouds come from [Live Cloud Maps](https://github.com/matteason/live-cloud-maps)
by Matt Eason (CC0) and contain modified EUMETSAT data. World wind comes from
NOAA's [Global Forecast System](https://www.ncei.noaa.gov/products/weather-climate-models/global-forecast)
(public domain). Weather warnings come from [MetService](https://www.metservice.com/)
(CC BY 4.0), the [US National Weather Service](https://www.weather.gov/)
(public domain), [MET Norway](https://www.met.no/en) (CC BY 4.0) and
[MeteoAlarm](https://meteoalarm.org/) (EUMETNET, with each country's national
weather service; UK warnings © Crown copyright, Met Office). Earthquakes come
from the [USGS](https://earthquake.usgs.gov/) (public domain) and
[GeoNet](https://www.geonet.org.nz/) (CC BY 3.0 NZ).
