# shellcheck shell=bash
# The old source pins are for standalone legacy tools only. The release uses modern_url and modern_sha.
upstream=The412Banner/Bachata-S4
revision=e688ce36b5a8c7339c2619b3b29f171ca933ed47
runtime_url=https://github.com/JICA98/Bachata-S4/releases/download/v0.1.8/bachatas4-0.1.8-release.apk
runtime_sha=7cd83fb8b1526d19bee3508ac984a454ce5e7cf71bbfc08ee29a5eb02d827587
checkout_upstream() {
  git init -q "$1"
  git -C "$1" remote add origin "https://github.com/$upstream.git"
  git -C "$1" fetch --no-tags --depth 1 origin "$revision"
  git -C "$1" checkout -q --detach FETCH_HEAD
  test "$(git -C "$1" rev-parse HEAD)" = "$revision"
}
checkout_vortek_sources() {
  bash runtime/scripts/checkout-component.sh winlator-app \
    https://github.com/brunodev85/winlator-app.git e113da42beefc39c69c8944b27c19c3703bfa856
}

modern_url=https://github.com/JICA98/Bachata-S4/releases/download/v0.2.8/bachatas4-0.2.8-release.apk
modern_sha=484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f
