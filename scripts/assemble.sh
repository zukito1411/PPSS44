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
    git submodule update --init externals/sdl3
    test "$(git -C externals/sdl3 rev-parse HEAD)" = d5af35e3fbb5bb6555ed00e69740d52af2a4e877
)
android=build/engine/android/BachataS4
if [[ ! -d staging ]]; then
    curl -fLsS --retry 4 "$runtime_url" -o build/core.apk
    echo "$runtime_sha  build/core.apk" | sha256sum -c -
    python3 scripts/runtime.py build/core.apk
fi
curl -fLsS --retry 4 "$modern_url" -o build/modern.apk
echo "$modern_sha  build/modern.apk" | sha256sum -c -
python3 scripts/modern.py build/modern.apk staging
python3 scripts/check-engines.py staging/assets-runtime
mkdir -p "$android/app/src/main/assets/runtime" "$android/core/runtime/src/main/jniLibs"
cp -a staging/jniLibs/. "$android/core/runtime/src/main/jniLibs/"
cp -a staging/assets-runtime/. "$android/app/src/main/assets/runtime/"
curl -fsSL --retry 4 "https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/download/v27-r4/Turnip_Gen8_V41.zip" -o build/Turnip_Gen8_V41.zip
echo "7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906  build/Turnip_Gen8_V41.zip" | sha256sum -c -
python3 scripts/release_catalog.py build/modern.apk "$android" build/Turnip_Gen8_V41.zip
python3 integration/overlay.py build/engine
# Provide the Java side of SDL 3.5.0 for JNI_OnLoad and audio callbacks.
sdl=build/engine/externals/sdl3
mkdir -p "$android/app/src/main/java/org/libsdl"
cp -r "$sdl/android-project/app/src/main/java/org/libsdl/app" "$android/app/src/main/java/org/libsdl/"
cp "$sdl/LICENSE.txt" "$android/app/src/main/assets/licenses/SDL.txt"
python3 scripts/notice.py build/modern.apk "$android/app/src/main/assets/licenses"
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
python3 "$root/scripts/bionic.py" "$root/build/modern.apk" app/build/outputs/apk/fdroid/release/*.apk "$root/build/PPSS44-unsigned.apk"
