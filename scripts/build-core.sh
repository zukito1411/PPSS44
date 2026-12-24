#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Run in a clean Debian trixie container. Only cross-compile the PS4 ARM64 engine.
set -euo pipefail
source scripts/upstream.sh
root=$PWD
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates git curl xz-utils zip unzip file patchelf pkg-config dpkg-dev \
  cmake ninja-build clang llvm lld gcc g++ make \
  gcc-aarch64-linux-gnu g++-aarch64-linux-gnu binutils-aarch64-linux-gnu \
  python3 python3-pyelftools python3-setuptools python3-yaml nodejs perl \
  libvulkan-dev libc6-dev libudev-dev uuid-dev \
  libx11-dev:arm64 libxext-dev:arm64 libudev-dev:arm64 uuid-dev:arm64
mkdir -p build/core
revision="$core_revision" checkout_upstream build/native
cd build/native
# Fetch just top-level source dependencies used by the Linux ARM64 target.
mapfile -t modules < <(git config --file .gitmodules --get-regexp '^submodule\..*\.path$' |
    awk '$2 ~ /^externals\// && $2 !~ /\/(mesa-kosmickrisp|winlator-app|vulkan-loader)$/ {print $2}')
git submodule update --init --depth 1 --jobs 4 -- "${modules[@]}" ||
    git submodule update --init --jobs 2 -- "${modules[@]}"
git submodule foreach --quiet 'if [ -f .gitmodules ]; then git submodule update --init --recursive --depth 1 --jobs 3; fi'
python3 "$root/native/integrate.py" .
export CMAKE_BUILD_PARALLEL_LEVEL=3
bash runtime/scripts/build-shadps4-arm64.sh
stage=runtime/build/shadps4-arm64-stage
install -m755 "$stage/bin/shadps4-arm64" "$root/build/core/shadps4-arm64-fex"
cd "$root/build/core"
aarch64-linux-gnu-strip --strip-debug shadps4-arm64-fex
cp "$root/build/native/$stage/needed.txt" .
readelf -d shadps4-arm64-fex | grep NEEDED
printf '%s\n' "$core_revision" > revision
sha256sum revision needed.txt shadps4-arm64-fex > SHA256SUMS
