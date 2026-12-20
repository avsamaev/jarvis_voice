#!/bin/bash
set -eu
j="${ANDROID_JAR:?Set ANDROID_JAR to API 35 android.jar}"
out="$PWD/build/wake"
mkdir -p "$out"
python3 - "$out/Endpoint.java" "${HA_IP:?Set HA_IP}" <<'PYTHON'
import ipaddress,sys
ip=ipaddress.IPv4Address(sys.argv[2])
if not ip.is_private:raise ValueError("Home LAN IPv4 expected")
open(sys.argv[1],"w").write('package local.jarvis.samsung; final class Endpoint {static final String URL="http://%s:8123/api/jarvis_voice";}' % ip)
PYTHON
src="$PWD/wake"
umask 077
cd "$out"
if ! test -f signer.p12; then
 openssl rand -hex 18 > pass
 keytool -genkeypair -alias wake -keyalg RSA -keysize 2048 -validity 3650 -dname CN=JarvisWake -keystore signer.p12 -storepass:file pass
fi
classes=$(mktemp -d)
javac -g:none -parameters --release 8 -classpath "$j" -d "$classes" "$src"/*.java Endpoint.java
d8 --min-api 28 --lib "$j" --output . "$classes"/local/jarvis/samsung/*.class "$classes"/io/homeassistant/companion/android/microwakeword/*.class
aapt2 compile --dir "$src/res" -o res.zip
aapt2 link res.zip --manifest "$src/AndroidManifest.xml" -I "$j" -A "$src/assets" -o base.apk
cp -R "$src/lib" .
zip -q base.apk classes.dex lib/arm64-v8a/libmicrowakeword.so
zipalign -f 4 base.apk aligned.apk
apksigner sign --ks signer.p12 --ks-pass file:pass --out wake.apk aligned.apk
apksigner verify wake.apk
