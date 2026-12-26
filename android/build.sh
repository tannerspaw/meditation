#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tools=${BUILD_TOOLS:-${ANDROID_HOME:-}/build-tools/35.0.0}
platform=${ANDROID_JAR:-${ANDROID_HOME:-}/platforms/android-35/android.jar}
mkdir -p build
out=$(mktemp -d "$PWD/build/work.XXXXXX")
mkdir "$out/classes" "$out/assets"
python3 build.py --android-assets "$out/assets"
"$tools/aapt2" compile --dir android/res -o "$out/res.zip"
"$tools/aapt2" link -I "$platform" --manifest android/AndroidManifest.xml \
    -A "$out/assets" -o "$out/base.apk" "$out/res.zip"
java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -bootclasspath "$platform:$tools/core-lambda-stubs.jar" \
    -d "$out/classes" android/MainActivity.java
"$tools/d8" --min-api 26 --lib "$platform" --output "$out" "$out"/classes/com/tannerspaw/purrvana/*.class
(cd "$out" && zip -q base.apk classes.dex)
"$tools/zipalign" -f 4 "$out/base.apk" "$out/aligned.apk"
key="$PWD/build/test.keystore"
if [[ ! -f "$key" ]]; then
    keytool -genkeypair -keystore "$key" -alias androiddebugkey -storepass android \
        -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug"
fi
"$tools/apksigner" sign --ks "$key" --ks-pass pass:android --out build/Purrvana.apk "$out/aligned.apk"
"$tools/apksigner" verify --verbose build/Purrvana.apk
"$tools/zipalign" -c 4 build/Purrvana.apk
for asset in Purrvana.html loop.ogg; do
    unzip -p build/Purrvana.apk "assets/$asset" | cmp - "$out/assets/$asset"
done
