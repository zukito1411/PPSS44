#!/usr/bin/env bash
set -euo pipefail
node --check app/assets/home.js
if [[ -z ${DOM_LIB:-} ]]; then
    mkdir -p build
    export DOM_LIB="$PWD/build/dom.mjs"
    curl -fsSL --retry 3 https://raw.githubusercontent.com/WebReflection/linkedom/6e2ae0ca56adc00f9e6e7d35971f22d676a454ff/worker.js -o "$DOM_LIB"
fi
echo "0f4d0c736eac11c98c1d7b7a041a0c36c8d5aa706dfeae64d84747d8b333f3d3  $DOM_LIB" | sha256sum -c -
node tests/home.mjs
