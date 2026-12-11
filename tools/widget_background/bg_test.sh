#!/usr/bin/env bash
# RBSB-Weather Desktop: desktop widget background behaviour on Cinnamon (X11), 2.5.3.
# Usage: DISPLAY_NUM=:77 bg_test.sh REPO OUTDIR      (REPO = the app source to test)
# Needs: a running Cinnamon (or Muffin) session on that display; xprop, xdotool, xwininfo,
# xterm; python3.12 with Mint's python3-pyqt6. Runs the real app with the test suite's local
# weather server (no internet), a covering xterm, and scripted refreshes, app windows,
# main window, Always on Top, minimise and close. One PASS/FAIL line per check;
# full stacking log in OUTDIR/stack.log. Created By Shane BlackbuRn
set -u
REPO="$1"; OUT="$2"; export DISPLAY="${DISPLAY_NUM:-:77}"; HERE="$(cd "$(dirname "$0")" && pwd)"; PY="${PYTHON:-/usr/bin/python3.12}"
xprop -root _NET_SUPPORTING_WM_CHECK | grep -q "window id" || { echo "no window manager on :77"; exit 2; }
echo "WM: $(cinnamon --version)"
rm -rf "$OUT"; mkdir -p "$OUT/cfg" "$OUT/cache" "$OUT/data"
export XDG_CONFIG_HOME="$OUT/cfg" XDG_CACHE_HOME="$OUT/cache" XDG_DATA_HOME="$OUT/data" HOME="$OUT"
"$PY" - <<PY
import sys; sys.path.insert(0, "$REPO")
from rbsb_weather.storage import SettingsStore
from rbsb_weather.models import Location
st = SettingsStore(); s = st.load()
s.locations = [Location("Auckland", -36.84853, 174.76349, "New Zealand", "Auckland", "Pacific/Auckland")]
s.selected = s.locations[0].key
s.desktop_widget = True; s.widget_x = 300; s.widget_y = 200; s.widget_on_top = False
s.update_check = False; s.alerts_notify = False; s.quakes_notify_near = False
st.save(s)
PY
CTL="$OUT/ctl"; : > "$CTL"
pkill -f "xterm.*COVER" 2>/dev/null
"$PY" "$HERE/app_ctl.py" "$REPO" 8 "$CTL" > "$OUT/app.log" 2>&1 & APP=$!
sleep 7
WID=$(printf '%d' "$(xdotool search --onlyvisible --name '^RBSB-Weather widget$' | head -1)")
xterm -geometry 110x36+150+80 -T COVER & XT=$!
sleep 2
COV=$(for w in $(xprop -root _NET_CLIENT_LIST | sed 's/.*# //; s/,//g'); do xprop -id $w WM_NAME | grep -q '"COVER"' && printf '%d\n' $w; done | head -1)
xdotool windowactivate --sync "$COV"; sleep 1
name() { case "$1" in "$WID") echo WIDGET;; "$COV") echo COVER;; *) printf '%b' "$(xprop -id $1 WM_NAME 2>/dev/null | sed -n 's/.*= "\(.*\)"/\1/p')" | cut -c1-24 | tr ' ' '_';; esac; }
order() { for w in $(xprop -root _NET_CLIENT_LIST_STACKING | sed 's/.*# //; s/,//g'); do echo -n "$(name $(printf '%d' $w)) "; done; }
active() { name "$(printf '%d' "$(xprop -root _NET_ACTIVE_WINDOW | awk '{print $NF}')")"; }
( last=""; while kill -0 $APP 2>/dev/null; do
    WID=$(printf '%d' "$(xdotool search --onlyvisible --name '^RBSB-Weather widget$' 2>/dev/null | head -1)" 2>/dev/null)
    l="[$(order)] front=$(active) widget=[$(xprop -id $WID _NET_WM_STATE 2>/dev/null | sed 's/.*= //; s/_NET_WM_STATE_//g')]"
    [ "$l" != "$last" ] && { echo "$(date +%T.%N | cut -c1-12) $l" >> "$OUT/stack.log"; last="$l"; }
    sleep 0.2; done ) &
MON=$!
PASS=0; FAIL=0
check() {  # check NAME EXPECT(below|above) [front]
  WID=$(printf '%d' "$(xdotool search --onlyvisible --name '^RBSB-Weather widget$' | head -1)")
  o=$(order); f=$(active); ow=" $o"
  wi=$(echo "$o" | tr ' ' '\n' | grep -n '^WIDGET$' | cut -d: -f1); ci=$(echo "$o" | tr ' ' '\n' | grep -n '^COVER$' | cut -d: -f1)
  pos=below; [ -z "$wi" ] && pos=missing; [ -n "$wi" ] && [ -n "$ci" ] && [ "$wi" -gt "$ci" ] && pos=above
  sk=$(xprop -id "$WID" _NET_WM_STATE 2>/dev/null | grep -o "SKIP_TASKBAR\|SKIP_PAGER" | sort -u | wc -l)
  ok=1; [ "$pos" != "$2" ] && ok=0; [ "$sk" != 2 ] && { ok=0; pos="$pos,ON-TASKBAR"; }; [ -n "${3:-}" ] && case "$f" in $3) ;; *) ok=0;; esac
  if [ $ok = 1 ]; then PASS=$((PASS+1)); r=PASS; else FAIL=$((FAIL+1)); r=FAIL; fi
  printf '%s  %-58s widget %-5s front=%-8s [%s]\n' "$r" "$1" "$pos" "$f" "$o"
  echo "$(date +%T) CHECK $r $1" >> "$OUT/stack.log"
}
cmd() { echo "$*" >> "$CTL"; echo "$(date +%T) CMD $*" >> "$OUT/stack.log"; sleep "${WAIT:-1.5}"; }
echo "window: transient=$(xprop -id $WID WM_TRANSIENT_FOR | sed 's/.*: //') type=$(xprop -id $WID _NET_WM_WINDOW_TYPE | sed 's/.*= //') user_time=$(xprop -id $WID _NET_WM_USER_TIME | sed 's/.*= //')"
echo "states:  $(xprop -id $WID _NET_WM_STATE | sed 's/.*= //')"
check "start: widget under another app" below COVER
sleep 25; check "after 3 automatic refreshes" below COVER
cmd refresh; cmd refresh; check "after 2 manual refreshes" below COVER
WAIT=1 cmd ping; check "app window appears (no focus), during" below COVER
sleep 3; check "app window closed again" below COVER
echo -e "ping\nrefresh" >> "$CTL"; sleep 1.2; check "app window + refresh together" below COVER; sleep 3
cmd show_main; check "main window opened from the tray (it's in front)" below "RBSB-Weather_*"
xdotool windowactivate "$COV"; sleep 2; check "back to the other app" below COVER
cmd refresh; check "refresh with the main window open behind" below COVER
cmd hide_main; check "main window closed to the tray" below COVER
cmd widget 0; cmd widget 1; WID=$(printf '%d' "$(xdotool search --onlyvisible --name '^RBSB-Weather widget$' | head -1)")
check "widget turned off and on again: no focus taken" below COVER
cmd states
WAIT=2.5 cmd ontop 1; check "Always on Top on: above other apps" above COVER
cmd refresh; check "Always on Top on: refresh, focus kept" above COVER
WAIT=2.5 cmd ontop 0; check "Always on Top off: back below" below COVER
cmd refresh; check "refresh after Always on Top off" below COVER
xdotool windowminimize "$COV"; sleep 2
vis=$(xwininfo -id $WID | sed -n 's/.*Map State: //p'); hid=$(xprop -id $COV _NET_WM_STATE | grep -c HIDDEN)
if [ "$vis" = IsViewable ] && [ "$hid" = 1 ]; then PASS=$((PASS+1)); echo "PASS  other app minimised: widget visible ($vis)"; else FAIL=$((FAIL+1)); echo "FAIL  other app minimised: widget $vis"; fi
xdotool windowactivate "$COV"; sleep 2; check "other app restored: widget covered again" below COVER
kill $XT; sleep 1
vis=$(xwininfo -id $WID | sed -n 's/.*Map State: //p')
if [ "$vis" = IsViewable ]; then PASS=$((PASS+1)); echo "PASS  other app closed: widget visible"; else FAIL=$((FAIL+1)); echo "FAIL  other app closed: widget $vis"; fi
echo "refreshes: $(grep -c REFRESH "$OUT/app.log")  states: $(grep STATES "$OUT/app.log" | cut -d' ' -f2-)"
echo "RESULT: $PASS passed, $FAIL failed"
echo quit >> "$CTL"; sleep 2; kill $APP $MON 2>/dev/null; wait 2>/dev/null
