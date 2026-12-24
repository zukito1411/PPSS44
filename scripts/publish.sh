#!/usr/bin/env bash
# Isolated signing job. Do not invoke downloaded code, log credentials or publish the vault.
set -euo pipefail
umask 077
export GH_REPO="$GITHUB_REPOSITORY"
[[ $GH_REPO == zukito1411/PPSS44 && $GITHUB_REF == refs/heads/main ]]
vault=ppss44-signing-v1
asset=ppss44-private.tar.gz
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
tools="$ANDROID_HOME/build-tools/36.0.0"
if [[ ! -x "$tools/apksigner" ]]; then
    "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" --install 'build-tools;36.0.0'
fi
"$tools/zipalign" -P 16 -f 4 build/PPSS44-unsigned.apk "$work/aligned.apk"
api="repos/$GH_REPO/releases"
inventory() {
    gh api --paginate --slurp "$api?per_page=100" | jq 'add // []' > "$work/list"
    jq --arg tag "$vault" '[.[] | select(.tag_name == $tag)]' "$work/list" > "$work/vault"
}
inventory
if jq -e --arg latest "android-v0.3.$GITHUB_RUN_NUMBER" \
    'any(.[]; (.tag_name | startswith("android-v0.3.")) and
     ((.tag_name | split(".") | last | tonumber) >= ($latest | split(".") | last | tonumber)))' "$work/list" >/dev/null; then
    echo "This version or a newer version has already been released." >&2
    exit 1
fi
# Only use the existing PPSS44 signer. Never generate or upload new signing material.
id=$(jq -er --arg name "$asset" 'select(length == 1 and .[0].draft == true) |
        [.[0].assets[] | select(.name == $name)] | select(length == 1) | .[0].id' "$work/vault")
gh api -H 'Accept: application/octet-stream' "$api/assets/$id" > "$work/copy.tar.gz"
for file in sign.p12 pass; do tar -xOzf "$work/copy.tar.gz" "$file" > "$work/$file"; done
echo "::add-mask::$(cat "$work/pass")"
cert=$(keytool -exportcert -alias ppss44 -storetype PKCS12 -keystore "$work/sign.p12" \
        -storepass:file "$work/pass" | sha256sum | cut -d' ' -f1)
[[ $cert == ba5a0c204a4685be35c8776c6836ca111d50e7fa543872ca0bf56bdc69b90e5b ]] || {
    echo "PPSS44 certificate does not match the published 0.2.16 signer." >&2
    exit 1
}
jq -e --arg cert "$cert" 'all(.[] | select(.tag_name | startswith("android-v"));
    (.body // "" | contains("Signer SHA-256 " + $cert)))' "$work/list" >/dev/null || {
    echo "Signing certificate changed. Stopping release." >&2
    exit 1
}
version=0.3.$GITHUB_RUN_NUMBER
tag=android-v$version
apk="PPSS44-$version-arm64.apk"
mkdir dist
"$tools/apksigner" sign --ks "$work/sign.p12" --ks-type PKCS12 --ks-key-alias ppss44 \
    --ks-pass "file:$work/pass" --v4-signing-enabled false \
    --out "dist/$apk" "$work/aligned.apk"
"$tools/apksigner" verify --verbose --print-certs "dist/$apk" > "$work/result"
grep -F "Signer #1 certificate SHA-256 digest: $cert" "$work/result"
"$tools/zipalign" -c -P 16 4 "dist/$apk"
python3 scripts/verify.py "dist/$apk"
(cd dist && sha256sum "$apk" > SHA256SUMS && sha256sum -c SHA256SUMS)
cat > "$work/notes" <<NOTES
Standalone PS4 emulator for ARM64 Android 12 and later. Includes the Lumen Gen4 native Android PS4 runtime and the PPSS44 Linux shadPS4/FEX build. Back up saves before switching engines.

Open **Options → Graphics driver** for your game. With an Android Turnip driver such as Gen8 V41 selected, **Game engine → Auto** uses Native Bionic on Android 13+ devices with 4 KB memory pages. Choose GLIBC for the built-in Gen8 v5. Native Bionic uses its own speed settings.

[Native Android PS4 sources](https://github.com/gs-soft-it/lumen-emu/tree/v0.1.8-spike-fexlab) · Device compatibility, game startup and frame rates are unverified. [Source and build instructions](https://github.com/$GH_REPO/tree/$GITHUB_SHA) · [Upstream PS4 sources](https://github.com/The412Banner/Bachata-S4/tree/7f3b198189cc1522f06084f3b25909c9a57de598)

Signer SHA-256 $cert
NOTES
gh release create "$tag" --target "$GITHUB_SHA" --title "PPSS44 $version · Android ARM64" \
    --notes-file "$work/notes" "dist/$apk" dist/SHA256SUMS
