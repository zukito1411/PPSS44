#!/usr/bin/env bash
# Build a review artifact for the upstream release signer. Never sign it with the PPSS44 key.
set -euo pipefail
source scripts/owner-source.sh
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}"
tools="$ANDROID_HOME/build-tools/36.0.0"
platform="$ANDROID_HOME/platforms/android-35/android.jar"
if [[ ! -x "$tools/d8" || ! -f "$platform" ]]; then
    "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" --install 'build-tools;36.0.0' 'platforms;android-35'
fi

mkdir -p build
work=$(mktemp -d build/skin.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
fetch() {
    local name=$1 url=$2 expected=$3
    if [[ ! -f "$name" ]]; then
        curl -fsSL --retry 4 "$url" -o "$work/download"
        echo "$expected  $work/download" | sha256sum -c -
        mv "$work/download" "$name"
    fi
    echo "$expected  $name" | sha256sum -c -
}

source_apk=build/bachata-0.2.8.apk
tool=build/apktool-3.0.3.jar
fetch "$source_apk" "$modern_url" "$modern_sha"
fetch "$tool" https://github.com/iBotPeaches/Apktool/releases/download/v3.0.3/apktool_3.0.3.jar \
    dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423

"$tools/apksigner" verify --print-certs "$source_apk" > "$work/upstream-cert"
grep -Fx 'Signer #1 certificate SHA-256 digest: a1d6e9aa7b3ff5ae3354f082b133b4d37b156be8aeaf704b0bfaaaee625761ee' "$work/upstream-cert"
java -jar "$tool" d --no-assets -o "$work/app" "$source_apk"
cp -R "$work/app/smali" "$work/pristine"
python3 scripts/skin.py "$work/app"
python3 scripts/paths.py "$work/pristine" "$work/app/smali"
java -Djava.awt.headless=true presentation/Icons.java "$work/app"
mkdir "$work/java" "$work/dex" "$work/bindings"
# Resolve the existing v0.2.8 view models at compile time. The bindings
# directory is classpath-only, so D8 cannot package any substitute classes.
java com.sun.tools.javac.Main -source 11 -target 11 -cp "$platform" -d "$work/bindings" presentation/Upstream.java
java com.sun.tools.javac.Main -source 11 -target 11 -cp "$platform:$work/bindings" -d "$work/java" presentation/{Wave,PpsDeck}.java
"$tools/d8" --release --min-api 31 --lib "$platform" --classpath "$work/bindings" --output "$work/dex" \
    "$work/java/space/co/ppss44/Wave.class" "$work/java"/PpsDeck*.class

java -jar "$tool" b "$work/app" -o "$work/shell.apk"
java -jar "$tool" d -r --no-assets -o "$work/roundtrip" "$work/shell.apk"
python3 scripts/package_skin.py "$source_apk" "$work" "$work/unsigned.apk"
"$tools/aapt" dump badging "$work/unsigned.apk" > "$work/badging"
grep -F "package: name='com.bachatas4.android.github' versionCode='26121411' versionName='0.2.8'" "$work/badging"
grep -F "application-label:'PPSS44'" "$work/badging"
grep -F "launchable-activity: name='com.bachatas4.android.MainActivity'" "$work/badging"
target=build/owner
mkdir -p "$target"
apk=PPSS44-0.2.8-owner-unsigned.apk
"$tools/zipalign" -P 16 -f 4 "$work/unsigned.apk" "$target/$apk"
"$tools/zipalign" -c -P 16 4 "$target/$apk"
python3 scripts/verify_owner.py "$target/$apk" --unsigned
python3 scripts/compare.py "$source_apk" "$target/$apk" "$target/comparison.json"
(cd "$target" && sha256sum "$apk" > SHA256SUMS)
echo "Ready for owner review and signing. The unsigned file cannot be installed."
