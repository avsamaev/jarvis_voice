#!/system/bin/sh
cd /data/local/tmp || exit 1
exec </dev/null
mkdir ha-kp.running || exit 1
trap "rmdir ha-kp.running" EXIT
exec >ha-kp-status 2>&1
[ "$(getprop ro.product.model)" = MiTV-MSSP1 ] || exit 1
home() { dumpsys window windows | grep mCurrentFocus | grep -q 'ru.kinopoisk.tv.hd.presentation.home.HomeActivity'; }
focus() { dumpsys activity top | grep -E ' V[^ ]+ \.F...... ' | tail -1; }
settings put global power_picture_off 1
am start -f 0x10008000 -n ru.kinopoisk.tv/.presentation.splash.SplashActivity
for i in $(seq 1 36); do
  home && break
  sleep 1
done
home || { echo profile-or-unavailable; exit 1; }
sleep 3
for i in $(seq 1 8); do
  home || exit 1
  case "$(focus)" in
    *app:id/searchButton\}) break ;;
    *app:id/homeButton\}) input keyevent 19 ;;
    *) input keyevent 21 ;;
  esac
  sleep 0.6
done
home && focus | grep -q 'app:id/searchButton}' || { echo no-search; exit 1; }
input keyevent 23
sleep 3
home && dumpsys activity top | grep -q ' V.*app:id/keyboardGroup}' || { echo no-keyboard; exit 1; }
input tap 890 381
sleep 1
home && focus | grep -q '272,160-328,240}' || { echo wrong-layout; exit 1; }
input keyevent 23 22 19 19 23 20 20 23 19 19 21 23 20 22 23
sleep 0.6
input keyevent 20 21 21 21 23 22 22 22 23 19 19 21 23 20 22 22 22 23 23 21 21 21 21 23 22 22 23
echo entered
