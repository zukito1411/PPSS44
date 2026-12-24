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
# Keep the older driver for existing selections. Fetch this alternate driver at build time only.
gen8=Turnip-gen8-v5-9c7e022-EMULATOR.zip
curl -fsSL --retry 4 "https://github.com/JICA98/bachata-s4-drivers/releases/download/gen8-v5/$gen8" -o build/gen8-v5.zip
echo "77f4435ceb1944c3bceacfbc9949f1c7b3d9b51cac3c6ef238bc8f8aa0bbf03e  build/gen8-v5.zip" | sha256sum -c -
python3 integration/overlay.py build/engine
cp build/gen8-v5.zip "$android/app/src/main/assets/drivers/gen8-v5.zip"
sed -e "s/turnip-gen8-EMULATOR.zip/gen8-v5.zip/g" -e "s/Turnip-gen8-v2-7fdde2f-EMULATOR.zip/$gen8/g" \
    -e "s/7fdde2f8f865dddc7dd709c8c184fd5fad014f63/9c7e022677dfa3abb356c2b6732cbd2e25783d01/g" \
    "$android/app/src/main/assets/licenses/mesa-turnip-gen8-NOTICE.txt" > "$android/app/src/main/assets/licenses/mesa-gen8-v5-NOTICE.txt"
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
