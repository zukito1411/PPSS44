<img src="app/assets/logo.png" alt="PPSS44" width="104">

# PPSS44

A landscape Android emulator for ARM64 phones. The standalone APK combines a console-style home screen, touch and controller navigation, quick settings and ZIP save backups with the Bachata S4 0.1.7 Android emulator, shadPS4 and FEX.

[Android releases](https://github.com/zukito1411/PPSS44/releases/latest) · [Build status](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml)

## Start playing

1. Use an ARM64 device running Android 12 or newer. Install the `PPSS44-…-arm64.apk` release. Keep your original app and save backups while testing. PPSS44 uses separate storage.
2. Tap **Add a game**. Let the bundled runtime finish installing, then tap the arrow. On a recognized Snapdragon 8s Gen 4, initial setup selects the included Turnip Gen8 driver. Other devices can choose a driver during setup.
3. Tap **Import game** and choose your own supported game folder or package. Allow enough storage for a local copy. Let the import finish, then press Back to return to Home.
4. Select the game tile and tap **Start**. With a controller use the D-pad, A to select, B to go back, and the shoulder buttons to switch tabs.

The emulator and the Gen8 driver ship in the APK. Games, firmware and personal saves are separate. This is an experimental build. Compatibility and speed depend on the game, the device and its driver.

## Settings

Select **Settings → Play style**. The new default takes effect on the next game launch. Individual game settings have priority.

| Play style | When to use it | Target |
| --- | --- | --- |
| Balanced | Start here | 720p, latest ready frame |
| Cooler | Try when the phone warms up | 540p, frames in order |
| Compatibility | Try for visual glitches | 720p, frames in order, extra buffer copies and direct memory access off |

These are display targets. Games can use their own internal resolution. All three presets enable the pipeline cache and leave shader dumps off. The two memory options changed by Compatibility can also be adjusted in Advanced settings.

The included Mesa driver is Gen8 v2 at `7fdde2f`. To use a different compatible driver, go to **Settings → Emulator → Advanced settings → Drivers**. Keep a copy of the driver ZIP that already works for you. PPSS44 cannot read the private settings of another installation.

## Save Data

Make a save inside the game once, close the game and select its tile. Open **Save Data**.

- **Back up game** copies the current progress. Tap that copy and choose **Export ZIP** to keep it outside the app.
- **Import ZIP** adds a local copy. Review its game ID, tap the copy, choose **Restore** and confirm. Restoring replaces all slots for that game and backs up the previous progress first.
- To undo, restore the previous backup. Check progress in the game before deleting any copy. Export important backups before uninstalling.

Restore supports PPSS44 whole-game archives and matching Bachata Save Manager v1 archives for the same local user. A matching ID cannot guarantee in-game compatibility. Encrypted console saves and automatic region conversion are unsupported. Archives are limited to 256 MiB compressed, 512 MiB unpacked and 4,096 entries.

## Build from source

[Android workflow](.github/workflows/android.yml) runs the tests on Ubuntu, checks out the [pinned Bachata source](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47), applies [the integration changes](integration/overlay.py) and compiles the Android project and its JNI libraries. The default build takes the native runtime and host libraries from the matching [Bachata v0.1.7 release](https://github.com/The412Banner/Bachata-S4/releases/tag/v0.1.7) after verifying [its SHA-256](scripts/upstream.sh). No upstream DEX or signing key is reused.

For a local unsigned build use a clean checkout with Git, Git submodules, a JDK 17, Node 22, Python 3, curl, Android command-line tools and `ANDROID_HOME` configured. Network access is required to build.

```sh
bash scripts/check.sh
bash scripts/assemble.sh
python3 scripts/verify.py build/PPSS44-unsigned.apk
```

To compile the native engine from pinned sources, use **Actions → PPSS44 standalone Android → Run workflow → rebuild_core**. This uses [the Debian build script](scripts/build-runtime.sh) and the same Android assembly and verification steps. The signed release is restricted to the main branch of this repository.

## Signing and updates

The signing job uses GitHub’s built-in workflow token. No custom repository variables or secrets are required. The first release creates an independent PPSS44 Android signing identity. Subsequent releases check its public certificate fingerprint against earlier releases. The APK signature, alignment, runtime inventory and file digests are checked before publishing.

**Maintainers must keep the signing backup draft unpublished.** It contains the private key and its password together. Anyone with push access can read the draft and sign updates. Restrict write access and review workflow changes carefully. Deleting the draft can break future updates.

## Credits and licensing

PPSS44 is an independent project. It has no affiliation with Sony or PPSSPP. See [COPYING](COPYING), the [upstream Android runtime notices](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/NOTICE.android-runtime.md), [component versions](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/runtime/locks/components.lock.json), [licenses](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47/LICENSES) and [Mesa Turnip notice](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/android/BachataS4/app/src/playstore/assets/licenses/mesa-turnip-gen8-NOTICE.txt).
