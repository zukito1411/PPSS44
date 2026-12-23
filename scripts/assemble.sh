#!/usr/bin/env bash
set -euo pipefail
source scripts/upstream.sh
root=$PWD
mkdir -p build
checkout_upstream build/engine
(
    cd build/engine
    git submodule update --init --recursive externals/winlator-app
    checkout_vortek_sources
)
android=build/engine/android/BachataS4
if [[ ! -d staging ]]; then
    curl -fLsS --retry 4 "https://github.com/$upstream/releases/download/v0.1.7/bachatas4-0.1.7-release.apk" -o build/core.apk
    echo "$runtime_sha  build/core.apk" | sha256sum -c -
    python3 scripts/runtime.py build/core.apk
fi
mkdir -p "$android/app/src/main/assets/runtime" "$android/core/runtime/src/main/jniLibs"
cp -a staging/jniLibs/. "$android/core/runtime/src/main/jniLibs/"
cp -a staging/assets-runtime/. "$android/app/src/main/assets/runtime/"
python3 integration/overlay.py build/engine
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
yes | sdkmanager --licenses >/dev/null 2>&1 || true
sdkmanager --install 'build-tools;36.0.0' 'ndk;30.0.14904198' 'cmake;3.22.1'
sdkmanager --list | grep -E 'platforms;android-37' || true
if ! sdkmanager --install 'platforms;android-37.0'; then
    sdkmanager --install 'platforms;android-37'
fi
# Let AGP locate the major/minor SDK package using the Android repository metadata.
cd "$android"
num=${GITHUB_RUN_NUMBER:-1}
bash gradlew :core:runtime:testDebugUnitTest --tests '*RuntimeProcessLauncherTest*' :app:assembleFdroidRelease --no-daemon --stacktrace \
    "-PVERSION_NAME=0.2.$num" "-PVERSION_CODE=$((20000+num))"
cp app/build/outputs/apk/fdroid/release/*.apk "$root/build/PPSS44-unsigned.apk"
