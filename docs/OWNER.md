# PPSS44 · Bachata S4 v0.2.8 owner handoff

**Status** — Unsigned, aligned Android package. Local build and static comparison passed. Official signing and device acceptance are pending. Never send the release key to this repository or to a contributor.

## What was built

The base is the [GitHub v0.2.8 APK](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8) with SHA-256 `484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f`. The app ID remains `com.bachatas4.android.github`, with version code `26121411`. This shares the original app’s identity and data. Use a dedicated device or test profile and back up data before replacing an existing install.

| Local check | Result |
| --- | --- |
| App identity | Original binary manifest, launcher, direct launch activity, provider authorities, permissions and process declarations retained. |
| Engine and graphics | 453 files matched byte for byte, including the manifest, 17 ARM64 libraries, bundled runtime and 11 driver packages. Both native PS4 and PS5 libraries and the FEX payload are intact. |
| Code | All 5,256 original Android classes present. Changes limited to 22 allowlisted UI or UI-text classes, new dashboard helpers, theme resources, artwork and display text. The app routes Start to the existing session view model and Add to the built-in picker. |
| Configuration | 95 PS4 and 19 PS5 rows matched after excluding title and help. Identifiers, types, allowed values, order, defaults and other machine fields matched. English help and the dashboard guide were revised. |
| UI checks | Verified 18 dashboard route patterns plus 10 entries in the setup and session graph, including shared routes. Exercised dashboard actions using a test bridge, PS4 and PS5 metadata, generated folder IDs, missing covers, controller keys and all guide topics. Checked nine landscape sizes from 568 × 320 through 1536 × 709 plus zero-height recovery. [Previews](previews/) use sample metadata. No sample titles ship in the APK. |

## Official signing

1. Compare the candidate with its own `SHA256SUMS` and `comparison.json`. From the project root with `ANDROID_HOME` set, run `python3 scripts/verify_owner.py build/owner/PPSS44-0.2.8-owner-unsigned.apk --unsigned`.
2. Use the owner’s existing private release process to sign the aligned file with the original GitHub edition certificate. Keep all signing credentials in that system. Do not realign or modify the file after signing.
3. Run `python3 scripts/verify_owner.py /path/to/officially-signed.apk`. This verifies package contents, alignment, signature and the public signer SHA-256 `a1d6e9aa7b3ff5ae3354f082b133b4d37b156be8aeaf704b0bfaaaee625761ee`. Re-run `python3 scripts/compare.py build/bachata-0.2.8.apk /path/to/officially-signed.apk signed-comparison.json` to compare the signed output with the release.

## Device acceptance before distribution

The original native runtime contains the diagnostic **host identity check failed**. Its bytes are unchanged. The unsigned candidate cannot establish runtime acceptance. The original certificate is necessary, and the engine may also validate other aspects of the modified APK. If the message recurs, stop release and have the upstream owner review its authorized build process. No identity checks have been disabled.

- Compare with a clean official v0.2.8 installation. Run initial setup, folder and PKG pickers, library, details, compatibility, notifications, downloads, profile, friends, settings, drivers, saves, patches and both trophy views. Check dialogs, large text, cutouts and reverse landscape with touch and a gamepad.
- On Snapdragon 8s Gen 4, use a legal CUSA15000 folder. Test Native Bionic with the user’s imported Android V41, then FEX with a compatible Linux driver. Confirm both launch paths independently, check the original session log for identity errors and verify sustained rendering, audio, touch, controller, suspend and resume.
- Verify a supported PS5 title, frame generation, display and performance controls, global versus per-game changes, driver persistence, patch selection, save export and restore with a disposable slot, trophy unlocks and direct launch. Reopen the app to confirm settings and saves persist.

Native Android navigation, every Compose screen and dialog layout, host acceptance, game rendering, performance and hardware input remain unverified. No gameplay or frame-rate claim is made.
