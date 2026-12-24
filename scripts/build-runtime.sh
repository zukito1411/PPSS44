#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Run only in an isolated Debian trixie build container.
set -euo pipefail
source scripts/upstream.sh
root=$PWD
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates git curl xz-utils zstd zip unzip file patchelf pkg-config dpkg-dev \
  cmake ninja-build clang llvm lld gcc g++ make \
  gcc-aarch64-linux-gnu g++-aarch64-linux-gnu binutils-aarch64-linux-gnu \
  python3 python3-pyelftools nodejs \
  libvulkan-dev libsdl2-dev libc6-dev libudev-dev uuid-dev \
  libx11-dev:arm64 libxext-dev:arm64 libudev-dev:arm64 uuid-dev:arm64 \
  libc6:arm64 libgcc-s1:arm64 libstdc++6:arm64 libvulkan1:arm64 libudev1:arm64 libuuid1:arm64 \
  libx11-6:arm64 libx11-xcb1:arm64 libxcursor1:arm64 libxext6:arm64 libxfixes3:arm64 libxi6:arm64 \
  libxrandr2:arm64 libxrender1:arm64 libxss1:arm64 libxcb1:arm64 libxcb-dri3-0:arm64 libxcb-present0:arm64 \
  libxcb-randr0:arm64 libxcb-render0:arm64 libxcb-shm0:arm64 libxcb-sync1:arm64 libxau6:arm64 libxdmcp6:arm64 \
  libxkbcommon0:arm64 libdbus-1-3:arm64 libsystemd0:arm64 zlib1g:arm64 libdrm2:arm64 \
  xkb-data
checkout_upstream engine
cd engine
git submodule update --init --recursive --jobs 4
checkout_vortek_sources
bash runtime/scripts/vendor-vortek.sh
bash runtime/scripts/build-vortek-client.sh
## The Debian staging script requires a probe. modern.py excludes it from the APK.
FAST_FDROID_BUILD=1 bash runtime/scripts/build-shadps4-x86_64.sh
bash runtime/scripts/build-box64-host.sh
bash runtime/scripts/build-shadps4-arm64.sh
node runtime/scripts/stage-debian-runtime.mjs
node runtime/scripts/package-runtime.mjs
mkdir -p "$root/staging"
cp -a android/BachataS4/core/runtime/src/main/jniLibs "$root/staging/jniLibs"
cp -a android/BachataS4/app/src/main/assets/runtime "$root/staging/assets-runtime"
