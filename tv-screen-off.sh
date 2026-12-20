[ "$(getprop ro.product.model)" = MiTV-MSSP1 ] || exit 1
dir=/data/local/tmp/ha_mitv_panel
mkdir -p "$dir" || exit 1
if [ "$(settings get global power_picture_off)" = 1 ]; then
  if dumpsys media_session | grep -q 'PlaybackState {state=3,'; then
    media dispatch pause
    touch "$dir/resume"
  fi
  if dumpsys audio | grep -A1 '^- STREAM_MUSIC:' | grep -q 'Muted: false'; then
    input keyevent KEYCODE_VOLUME_MUTE
    touch "$dir/unmute"
  fi
  sleep 0.4
  settings put global power_picture_off 0
fi
