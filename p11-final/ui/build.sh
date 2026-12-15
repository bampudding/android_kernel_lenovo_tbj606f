#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK=/opt/android-sdk
BT=$SDK/build-tools/37.0.0
JAR=$SDK/platforms/android-37.0/android.jar
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
mkdir -p "$OUT"/{stubs,classes,dex,res}
javac --release 11 -d "$OUT/stubs" $(find stubs -name '*.java')
javac --release 11 -cp "$JAR:$OUT/stubs" -d "$OUT/classes" $(find src -name '*.java')
"$BT/d8" --min-api 36 --lib "$JAR" --classpath "$OUT/stubs" --output "$OUT/dex" $(find "$OUT/classes" -name '*.class')
"$BT/aapt2" compile --dir res -o "$OUT/res"
"$BT/aapt2" link -I "$JAR" --manifest AndroidManifest.xml -A assets -o "$OUT/unsigned.apk" "$OUT"/res/*.flat
(cd "$OUT/dex"; zip -q "$OUT/unsigned.apk" classes.dex)
"$BT/zipalign" -f 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
KEY="$HOME/.local/share/p11-desktopcrop/signing.jks"
mkdir -p "$(dirname "$KEY")"
if [ ! -e "$KEY" ]; then
  umask 077
  keytool -genkeypair -keystore "$KEY" -storepass android -keypass android -alias p11desktopcrop -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=P11 Desktop Crop Test" >/dev/null 2>&1
fi
"$BT/apksigner" sign --ks "$KEY" --ks-pass pass:android --key-pass pass:android --ks-key-alias p11desktopcrop --out dist/P11DesktopCrop-v1.4.apk "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose --print-certs dist/P11DesktopCrop-v1.4.apk
"$BT/aapt" dump badging dist/P11DesktopCrop-v1.4.apk | sed -n '1,12p'
sha256sum dist/P11DesktopCrop-v1.4.apk
