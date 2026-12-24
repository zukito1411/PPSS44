#!/usr/bin/env bash
# PPSS44-signed build. The upstream-signed edition has its own build script.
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
if [[ ! -f build/core.apk ]]; then
    curl -fLsS --retry 4 "$runtime_url" -o build/core.apk
fi
echo "$runtime_sha  build/core.apk" | sha256sum -c -
python3 scripts/runtime.py build/core.apk
python3 scripts/check-engines.py staging/assets-runtime
curl -fLsS --retry 4 "$modern_url" -o build/modern.apk
echo "$modern_sha  build/modern.apk" | sha256sum -c -
mkdir -p "$android/app/src/main/assets/runtime" "$android/core/runtime/src/main/jniLibs"
cp -a staging/jniLibs/. "$android/core/runtime/src/main/jniLibs/"
cp -a staging/assets-runtime/. "$android/app/src/main/assets/runtime/"
python3 scripts/release_catalog.py build/modern.apk "$android"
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
export PPSS44_DRIVERS="$PWD/app/src/main/assets/drivers"
bash gradlew :core:runtime:testDebugUnitTest --tests '*RuntimeProcessLauncherTest*' --tests '*ReleaseProfileTest*' \
    :feature:drivers:testDebugUnitTest :feature:settings:testDebugUnitTest --tests '*ProfileTransferTest*' --tests '*SettingsViewModelTest*' --tests '*RawConfigViewModelTest*' \
    :app:assembleFdroidRelease --no-daemon --stacktrace \
    "-PVERSION_NAME=0.2.$num" "-PVERSION_CODE=$((20000+num))"
cp app/build/outputs/apk/fdroid/release/*.apk "$root/build/PPSS44-unsigned.apk"
