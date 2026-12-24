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
if jq -e --arg latest "android-v0.2.$GITHUB_RUN_NUMBER" \
    'any(.[]; (.tag_name | startswith("android-v0.2.")) and
     ((.tag_name | split(".") | last | tonumber) >= ($latest | split(".") | last | tonumber)))' "$work/list" >/dev/null; then
    echo "This version or a newer version has already been released." >&2
    exit 1
fi
if jq -e 'length == 0' "$work/vault" >/dev/null; then
    if jq -e 'any(.[]; (.tag_name | startswith("android-v")) or (.body // "" | contains("Signer SHA-256"))) ' "$work/list" >/dev/null; then
        echo "Signing backup missing. Refusing to rotate the key." >&2
        exit 1
    fi
    openssl rand -hex 32 > "$work/pass"
    echo "::add-mask::$(cat "$work/pass")"
    keytool -genkeypair -alias ppss44 -storetype PKCS12 -keyalg RSA -keysize 3072 \
        -validity 10000 -dname 'CN=PPSS44 Android' -keystore "$work/sign.p12" \
        -storepass:file "$work/pass" -noprompt
    tar -czf "$work/$asset" -C "$work" sign.p12 pass
    gh release create "$vault" --draft --target "$GITHUB_SHA" \
        --title 'DO NOT PUBLISH — private Android signing backup' \
        --notes 'Publishing this draft exposes the PPSS44 signing credentials. Keep it private. Do not delete or rename.' \
        "$work/$asset" >/dev/null
    inventory
fi
id=$(jq -er --arg name "$asset" 'select(length == 1 and .[0].draft == true) |
        [.[0].assets[] | select(.name == $name)] | select(length == 1) | .[0].id' "$work/vault")
gh api -H 'Accept: application/octet-stream' "$api/assets/$id" > "$work/copy.tar.gz"
if [[ -f "$work/$asset" ]]; then cmp "$work/$asset" "$work/copy.tar.gz"; fi
for file in sign.p12 pass; do tar -xOzf "$work/copy.tar.gz" "$file" > "$work/$file"; done
echo "::add-mask::$(cat "$work/pass")"
cert=$(keytool -exportcert -alias ppss44 -storetype PKCS12 -keystore "$work/sign.p12" \
        -storepass:file "$work/pass" | sha256sum | cut -d' ' -f1)
jq -e --arg cert "$cert" 'all(.[] | select(.tag_name | startswith("android-v"));
    (.body // "" | contains("Signer SHA-256 " + $cert)))' "$work/list" >/dev/null || {
    echo "Signing certificate changed. Stopping release." >&2
    exit 1
}
version=0.2.$GITHUB_RUN_NUMBER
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
Standalone experimental build for ARM64 phones running Android 12 or later. Install the APK and open Add a game for first-time setup. Use games you own. Game files and personal saves are separate.

Linked games now get a full folder scan on launch. Existing links work without re-adding your game.

For Maxiboost ON (CUSA15000), this build includes Turnip Gen8 v5 and one automatic alternate-engine attempt if the managed runtime exits with code 133 before showing a frame. A successful fallback is remembered after 120 presented frames. No manual profile changes are required.

Choose **Add a game → Play from folder** to use an extracted local game without copying it. Select the folder holding eboot.bin. Android may request All files access, which grants broad read and write access to shared storage. Use **Import a copy** if you prefer to keep that off.

Advanced settings now use the full landscape screen with a scrollable side menu, plain-language descriptions and tap-to-select choices. Settings backups and saved game progress have separate controls.

Includes the Bachata S4 v0.1.7 Android interface with shadPS4 and FEX. Maxiboost starts with the [v0.2.0 ARM64 engine](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.0). The default build also includes the [v0.1.8 ARM64 engine](https://github.com/JICA98/Bachata-S4/releases/tag/v0.1.8) for compatibility. The upstream x86 placeholder is excluded. Performance and game compatibility vary. Keep your existing saves and app until you have tested this build.

[PPSS44 source and build instructions](https://github.com/$GH_REPO/tree/$GITHUB_SHA) · [ARM64 core](https://github.com/zenithblue-oss/shadps4-arm64) · [Bachata S4 source](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47)

Signer SHA-256 $cert
NOTES
gh release create "$tag" --target "$GITHUB_SHA" --title "PPSS44 $version · Android ARM64" \
    --notes-file "$work/notes" "dist/$apk" dist/SHA256SUMS
