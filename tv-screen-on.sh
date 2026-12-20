[ "$(getprop ro.product.model)" = MiTV-MSSP1 ] || exit 1
dir=/data/local/tmp/ha_mitv_panel
settings put global power_picture_off 1
if [ -f "$dir/unmute" ]; then
  if dumpsys audio | grep -A1 '^- STREAM_MUSIC:' | grep -q 'Muted: true'; then
    input keyevent KEYCODE_VOLUME_MUTE
  fi
  rm -f "$dir/unmute"
fi
if [ -f "$dir/resume" ]; then
  media dispatch play
  rm -f "$dir/resume"
fi
