#!/bin/bash
set -eu
j="${TV_ANDROID_JAR:?Set TV_ANDROID_JAR to API 28 android.jar}"
src="$PWD/night-clock"
mkdir -p build
cd build
umask 077
mkdir -p nightclock/classes
cd nightclock
if ! test -f signer.p12; then
 openssl rand -hex 18 > pass
 keytool -genkeypair -alias jarvis -keyalg RSA -keysize 2048 -validity 3650 -dname CN=JarvisTV -keystore signer.p12 -storepass:file pass
fi
javac -g:none -parameters --release 8 -classpath "$j" -d classes "$src/Clock.java"
d8 --min-api 26 --lib "$j" --output . classes/local/jarvis/nightclock/*.class
aapt package -f -M "$src/AndroidManifest.xml" -I "$j" -F temp.apk
aapt add temp.apk classes.dex
apksigner sign --ks signer.p12 --ks-pass file:pass --out clock.apk temp.apk
apksigner verify clock.apk
