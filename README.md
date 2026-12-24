<img src="app/assets/logo.png" alt="PPSS44" width="104">

# PPSS44

PPSS44 brings its original blue wave home screen, horizontal row of square game covers, enlarged selection and Start strip to the [Bachata S4 v0.2.8 Android GitHub edition](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8). PPSS44 has its own app ID and signing certificate. **Local PS4 launches can fail with “host identity check failed”.** See the launch options below.

[Android releases](https://github.com/zukito1411/PPSS44/releases/latest) · [Build status](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml)

## Start playing

1. Install the ARM64 APK on Android 12 or later. Complete the first launch setup.
2. Use **Add a game** to choose your own game folder or PKG file. Keep a linked folder in place and accessible to Android.
3. Open **Settings → Graphics drivers** to choose the phone driver or a compatible custom driver. If you install a driver ZIP, select it afterwards. The 11 bundled packages come from Bachata S4 v0.2.8.
4. Highlight a game and choose **Options → Game settings** to customize it. **Use main setting** returns an option to its shared value. Restart the game to apply changes.

Swipe or use the D-pad to select a game. Tap the highlighted game or press A to open it. Press the controller’s Start button for **Options**. Use L1 and R1 to switch between Home, Library and Settings. **Settings → All settings** opens the full native menu.

### PS4 launch options

The first time you start an installed PS4 title from the PPSS44 tiles, choose where to run it. Change this later with **Options → Launch options**.

- **PPSS44** uses the library, settings, drivers and saves in this app. The bundled PS4 runtime has rejected the independently signed build during startup. Driver selection does not change the app identity.
- **Bachata S4 · GitHub edition** opens the separately installed, officially signed app. Install the [official GitHub APK](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8), open it and add the same game there first. Then choose **Start and remember** in PPSS44. The tile sends only the game ID after checking the installed app’s signer. Bachata S4 uses its own settings, drivers and saves. PPSS44 cannot confirm whether the other app has the game or whether it started successfully.

This choice applies to the PPSS44 tiles. Launches from native detail screens and PS5 launches keep their existing behavior. Games and firmware are separate. Hardware, edition and signature requirements still apply.

## Updating from earlier PPSS44 builds

**Export important saves and settings before updating.** This build retains the PPSS44 application ID and release certificate. Bachata’s own setup and data handling now run directly. The restored tiles show the current Bachata library. Old PPSS44-only folder links, quick presets and backup tools are outside this interface. You may need to select your game folders and drivers again. The extra V41 driver is no longer bundled. Keep a separate copy of old backups until you have checked your progress in-game.

PPSS44 and official Bachata S4 installations have separate app data. The PPSS44 version number follows the build sequence. Its emulator version is pinned independently.

## How the build works

The input is the **complete upstream release APK**. The matching Android frontend source was not available in the public release repository. The [assembly script](scripts/assemble.sh) verifies the APK and Apktool against pinned SHA-256 values before use. The earlier 0.1.7 activity, profile script and custom runtime scripts are excluded from the release.

- [PpsDeck.java](presentation/PpsDeck.java) hosts the [original home interface](app/assets/index.html) inside the existing Android home destination. It reads the live game list and cover art, invokes the native import picker and routes game options to their native screens. [Upstream.java](presentation/Upstream.java) supplies compile-time signatures only. Its classes are never packaged.
- [Presentation changes](scripts/skin.py) target the release’s resource IDs, app identity, theme colors, selected tile sizes, visible labels and dashboard drawing pass. [Wave.java](presentation/Wave.java) draws the PPSS44 wave using the existing animation clock. It has no game, storage or controller logic.
- [English menu text](presentation/qe.txt) and [advanced options](presentation/fy2.txt) replace individual labels and explanations. [PS4](presentation/shadps4.txt) and [PS5](presentation/ps5.txt) descriptions are keyed to the upstream settings in order. Only the title and help fields change in these catalogs.
- [Packaging](scripts/package_skin.py) decodes the rebuilt Android code a second time and compares all 5,256 classes with the expected edits. The original libraries, runtime archive, driver ZIPs, patches, credits, licenses and other data come directly from the verified release.
- [Verification](scripts/verify.py) checks the upstream class inventory and a digest of all non-UI files, including each setting’s key, type, default, choices, scope, limits and other behavior fields. A future release needs a fresh comparison of its UI and data before changing the pinned version.

### Local build

Use Linux with JDK 17 or 21, Python 3.10+, curl and the Android SDK. Set `ANDROID_HOME` and install Android build tools 36.0.0 and platform 35. The platform supplies the Android view and graphics APIs. The application keeps the upstream minimum SDK 31 and target SDK 37.

```sh
bash scripts/assemble.sh
python3 scripts/verify.py build/PPSS44-unsigned.apk
```

Run `bash scripts/check.sh` with Node.js and a JDK to check home navigation, launch choices and the legacy utilities. The unsigned APK is an intermediate file. The [Android workflow](.github/workflows/android.yml) checks builds on `ppss44/**` branches. Only `main` in the PPSS44 repository can sign and publish. Automatic updates use the same PPSS44 certificate as earlier releases.

Before relying on a build, check setup, an existing library, folder access, game launch, global and game-specific driver selections, saving and loading on a physical phone. Package verification alone cannot establish gameplay compatibility.

## Signing and updates

The signing job uses GitHub’s built-in workflow token. The first release creates an independent PPSS44 Android signing identity. Subsequent releases check its public certificate fingerprint against earlier releases. The APK signature, alignment, runtime inventory and file digests are checked before publishing.

**Maintainers must keep the signing backup draft unpublished.** It contains the private key and its password together. Anyone with push access can read the draft and sign updates. Restrict write access and review workflow changes carefully. Deleting the draft can break future updates.

## Credits and licensing

PPSS44 is an independent modification. Credit for the emulator and Android frontend belongs to the Bachata S4 contributors. PPSS44 has no affiliation with Sony, PPSSPP or the official Bachata S4 project.

See [COPYING](COPYING), [PPSS44 notices](presentation/NOTICE.txt), [Bachata S4](https://github.com/JICA98/Bachata-S4), [Android runtime notices](https://github.com/JICA98/Bachata-S4/blob/v0.2.8/NOTICE.android-runtime.md), [PS4 core and runtime sources](https://github.com/zenithblue-oss/shadps4-arm64) and [PS5 core sources](https://github.com/JICA98/bachata-s5-core). The upstream app is GPL-2.0-or-later, the PS5 core is GPL-2.0-only and other components retain their respective licenses.
