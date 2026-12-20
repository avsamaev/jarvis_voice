fail() { echo "Error: $*"; exit 1; }
[ "$(getprop ro.product.model)" = MiTV-MSSP1 ] || fail model
dir=/data/local/tmp/ha_mitv_panel
state=$dir/night
mkdir -p "$dir" || fail directory
valid() {
  case "$1" in ''|*[!0-9]*) return 1;; esac
  [ "$1" -le 100 ]
}
restore() {
  read -r light level muted panel < "$state" || fail state
  valid "$light" && valid "$level" || fail range
  settings put global power_picture_off "$panel" || fail panel
  am force-stop local.jarvis.nightclock || fail clock
  settings put global picture_backlight "$light" || fail light
  if [ "$muted" = true ]; then
    media volume --stream 3 --set 0 || fail mute
    # Keep the original level for a later explicit screen-on command.
    if [ -f "$dir/unmute" ]; then echo "$level" > "$dir/night_level"; fi
  else
    media volume --stream 3 --set "$level" || fail volume
  fi
  rm -f "$state"
}
if [ "$mode" = stop ]; then
  if [ -f "$state" ]; then restore; fi
  exit 0
fi
pm path local.jarvis.nightclock | grep -q '^package:' || fail apk
if [ ! -f "$state" ]; then
  light=$(settings get global picture_backlight)
  panel=$(settings get global power_picture_off)
  audio=$(dumpsys audio | grep -A5 '^- STREAM_MUSIC:')
  level=$(echo "$audio" | sed -n 's/.*(speaker): \([0-9]*\),.*/\1/p')
  muted=$(echo "$audio" | awk '/Muted:/{print $2}')
  valid "$light" && valid "$level" || fail range
  case "$panel:$muted" in [01]:true|[01]:false) ;; *) fail state;; esac
  echo "$light $level $muted $panel" > "$state" || fail save
fi
if dumpsys media_session | grep -q 'PlaybackState {state=3,'; then
  media dispatch pause || fail pause
  sleep 0.5
  if dumpsys media_session | grep -q 'PlaybackState {state=3,'; then fail playing; fi
fi
settings put global picture_backlight 1 || fail light
am start -W -n local.jarvis.nightclock/.Clock | grep -q 'Status: ok' || fail clock
media volume --stream 3 --set 1 || fail volume
settings put global power_picture_off 1 || fail panel
