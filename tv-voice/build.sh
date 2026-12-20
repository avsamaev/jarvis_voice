#!/bin/bash
set -eu
j="${TV_ANDROID_JAR:?Set TV_ANDROID_JAR to API 28 android.jar}"
mkdir -p "$PWD/build/tv"
src="$PWD/tv-voice"
cd "$PWD/build/tv"
umask 077
mkdir -p jarvis/classes
cd jarvis
if ! test -f signer.p12; then
 openssl rand -hex 18 > pass
 keytool -genkeypair -alias jarvis -keyalg RSA -keysize 2048 -validity 3650 -dname CN=JarvisTV -keystore signer.p12 -storepass:file pass
fi
javac -g:none -parameters --release 8 -classpath "$j" -d classes "$src/Speak.java" "$src/Duck.java"
d8 --min-api 26 --lib "$j" --output . classes/local/mitv/jarvis/*.class
aapt package -f -M "$src/AndroidManifest.xml" -I "$j" -F temp.apk
aapt add temp.apk classes.dex
apksigner sign --ks signer.p12 --ks-pass file:pass --out voice.apk temp.apk
apksigner verify voice.apk
