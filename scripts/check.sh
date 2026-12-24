#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
node --check app/assets/home.js
node tests/profiles.js
if [[ -z ${DOM_LIB:-} ]]; then
    curl -fsSL --retry 3 https://raw.githubusercontent.com/WebReflection/linkedom/6e2ae0ca56adc00f9e6e7d35971f22d676a454ff/worker.js -o "$tmp/dom.mjs"
    echo "0f4d0c736eac11c98c1d7b7a041a0c36c8d5aa706dfeae64d84747d8b333f3d3  $tmp/dom.mjs" | sha256sum -c -
    export DOM_LIB="$tmp/dom.mjs"
fi
node tests/home.mjs
node tests/standalone.mjs
if [[ -z ${JSON_LIB:-} ]]; then
    JSON_LIB="$tmp/json.jar"
    curl -fsSL --retry 3 https://repo.maven.apache.org/maven2/com/vaadin/external/google/android-json/0.0.20131108.vaadin1/android-json-0.0.20131108.vaadin1.jar -o "$JSON_LIB"
fi
java com.sun.tools.javac.Main -cp "$JSON_LIB" -d "$tmp" app/src/space/co/ppss44/{BachataIndex,TitleInfo,GameFolder,GameScan,BootPlan,SaveVault,PowerPlan}.java tests/*.java
java -cp "$tmp:$JSON_LIB" PowerPlanTest
g++ -std=c++20 -O2 -Wall -Wextra -Werror tests/handheld.cpp -o "$tmp/handheld"
"$tmp/handheld"
java -cp "$tmp:$JSON_LIB" SfoTest
java -cp "$tmp:$JSON_LIB" GameFolderTest "$tmp/storage"
java -cp "$tmp:$JSON_LIB" BootPlanTest
python3 tests/fixtures.py "$tmp"
java -cp "$tmp:$JSON_LIB" VaultTest "$tmp"/{first,second,other}.zip
