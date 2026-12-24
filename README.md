<img src="app/assets/logo.png" alt="PPSS44" width="104">

# PPSS44

PPSS44 is a landscape Android PS4 emulator with a blue wave home screen and a horizontal row of square game covers. **Start** opens the game in the same app. There is no launcher handoff or second emulator to install.

[Android releases](https://github.com/zukito1411/PPSS44/releases/latest) · [Android builds](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml)

## Which build to use

| | PPSS44 standalone | v0.2.8 for upstream signing |
| --- | --- | --- |
| Intended use | Regular installable release | Owner review and signing only |
| Android package | `space.co.ppss44.integrated` | `com.bachatas4.android.github` |
| Signing | Existing PPSS44 certificate | Bachata GitHub release signer required |
| Engine | [v0.1.7 ARM64/FEX](https://github.com/The412Banner/Bachata-S4/releases/tag/v0.1.7) | Complete [Bachata S4 v0.2.8 GitHub edition](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8) |
| Graphics | System via Vortek and six Linux ARM64 driver packages | Original v0.2.8 runtime and driver selection |
| Scope | PS4 with the v0.2.8 PS4 settings catalog. Some newer options may have no effect on this core. | Upstream PS4 and experimental PS5 support, including Bionic and frame generation where supported |

The v0.2.8 PS4 runtime reported “host identity check failed” on builds signed by PPSS44. Its host checks are intact. The independent release uses the public Android source and matching runtime from the same v0.1.7 build. Both variants use the PPSS44 logo and home layout.

## Before updating

Back up saves and settings. The standalone app keeps its package and update certificate. It opens a separate game database and settings store to avoid downgrading the newer database. Existing PS4 folders under `files/games/<title ID>` can appear directly. You may need to link other folders again, reselect drivers and reapply preferences. Keep your backups until you have confirmed the game loads your progress.

1. Install the signed ARM64 APK on Android 12 or newer. Select **Add a game**.
2. Link a local extracted folder with `eboot.bin` and `sce_sys/param.sfo`, or import a copy. Direct access can require Android’s broad **All files access** permission. For narrower access, use **Copy folder** or **Import PKG**.
3. Select a game and press **Start**. Complete setup if prompted. System uses the phone’s Vulkan driver through the experimental Vortek transport.
4. For custom drivers, use **Settings → Graphics drivers** or the game's **Options** menu. Install a compatible Linux ARM64 driver, then select it. Turnip targets Adreno and PanVK targets supported Mali devices. Android Bionic driver ZIPs cannot load in this build.
5. Use **Save Data** for local game backups. Games, firmware and save files are separate.

## Development

The main workflow compiles the Android frontend from [the pinned source](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47). It checks the runtime archive, loader, Vortek revisions and APK contents before signing. [The runtime pins](scripts/upstream.sh) specify the source, core distribution and v0.2.8 data archive. The v0.2.8 APK supplies the independent build’s catalog and compatible driver assets only.

On Linux with JDK 17, Node.js, Python 3.10+, Git, curl and the Android command-line tools available under `ANDROID_HOME`, use a clean checkout.

```sh
bash scripts/check.sh
bash scripts/assemble.sh
python3 scripts/verify.py build/PPSS44-unsigned.apk
```

With Playwright for Python and Chromium installed, run `python3 tests/home_viewport.py build/PPSS44-unsigned.apk` to check the packaged dashboard. Test actual gameplay, saves, controller input and driver selection on an ARM64 device before relying on a build.

### Owner signing for the v0.2.8 variant

The separate **PPSS44-0.2.8-owner-unsigned** artifact contains an aligned APK and SHA256SUMS. It is not installable. The owner can reproduce it with `bash scripts/assemble-owner.sh` and review the changes before using their own signing system. Never provide private signing material to this project. The PPSS44 release job cannot sign or publish this variant.

After signing, run `python3 scripts/verify_owner.py path/to/signed.apk`. The verifier checks alignment, package contents and the public signing certificate fingerprint of Bachata S4 v0.2.8. This variant shares the Bachata GitHub edition’s application ID, version code and data location. Installing it with the matching signature can replace an existing Bachata installation. It cannot update a PPSS44-signed installation. Approval and a valid signature alone do not establish game compatibility.

## Credits and licensing

Credit for the original emulator and frontend belongs to Bachata S4, shadPS4 and their contributors. PPSS44 has no affiliation with Sony or PPSSPP. See [COPYING](COPYING), [source notices](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/NOTICE.android-runtime.md), [Bachata S4](https://github.com/JICA98/Bachata-S4), [ARM64 sources](https://github.com/zenithblue-oss/shadps4-arm64) and [PS5 core](https://github.com/JICA98/bachata-s5-core). The included components retain their respective licenses.

Keep the PPSS44 signing backup draft private. Access to it permits signing PPSS44 updates. Restrict repository write access and review workflow changes before publishing.
