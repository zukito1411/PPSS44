# shellcheck shell=bash
# Independent app source, protocol-1 runtime and latest presentation data.
upstream=The412Banner/Bachata-S4
revision=e688ce36b5a8c7339c2619b3b29f171ca933ed47
core_revision=7f3b198189cc1522f06084f3b25909c9a57de598
support_url=https://github.com/zukito1411/PPSS44/releases/download/android-v0.2.16/PPSS44-0.2.16-arm64.apk
support_sha=241269399a2cebe2bb81ae7028c45ff825fb467b70fbf1b57c8621e5c70a5425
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



