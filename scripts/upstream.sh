# shellcheck shell=bash
# Both paths use exactly the sources for the native release.
upstream=The412Banner/Bachata-S4
revision=e688ce36b5a8c7339c2619b3b29f171ca933ed47
runtime_sha=70791757389a3624ba31d21487a711d9d38f1c2d4b28b5db561c1788b0370646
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
