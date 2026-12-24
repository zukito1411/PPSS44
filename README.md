<img src="app/assets/logo.png" alt="PPSS44" width="104">

# PPSS44

A landscape Android emulator for ARM64 phones. The standalone APK combines a console-style home screen, touch and controller navigation, quick settings and ZIP save backups with the Bachata S4 0.1.7 Android interface and ARM64 runtimes, shadPS4 and FEX.

[Android releases](https://github.com/zukito1411/PPSS44/releases/latest) · [Build status](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml)

## Start playing

1. Use an ARM64 device running Android 12 or newer. Install the `PPSS44-…-arm64.apk` release. Keep your original app and save backups while testing. PPSS44 uses separate storage.
2. Tap **Add a game → Play from folder**. Use the Android file picker to choose the extracted game folder containing `eboot.bin` and `sce_sys/param.sfo`, such as `PS4/CUSA15000`. Choose **Use this folder**. Keep the folder on your phone or SD card.
3. If Android asks for **All files access**, granting it lets PPSS44 read and write shared storage beyond the chosen folder. The engine needs direct file paths. You can decline and choose **Import a copy or manage games → Add Game → Copy folder** instead. Package files still require **Import PKG**.
4. Select the game tile and tap **Start**. On first use, let setup finish and tap the arrow. On a recognized Snapdragon 8s Gen 4 the initial setup selects the bundled Gen8 driver. Other devices can choose a driver.

Direct play checks the game ID and walks every subfolder only when you link or relink a game. Start checks the title and boot file, then opens the original folder. It opens each file, checks its size and reads the first and last bytes of nonempty files. This detects unreadable files without copying the game. It cannot prove the game is complete or find damage in the middle of an archive. Saves, reports, settings and the installed engine still use app storage. A linked game takes priority over an existing imported copy with the same ID. The app keeps both. **Options → Remove link** forgets the location and shows the imported copy again if it exists. If you move a game, use **Choose folder again**. Cloud folders and protected Android folders are unsupported.

The emulator and the Gen8 driver ship in the APK. Games, firmware and personal saves are separate. This is an experimental build. Compatibility and speed depend on the game, the device and its driver.

## Settings

**Settings → Emulator → Advanced settings** opens the full landscape view. Swipe up on the left to see all sections. Use the right pane for controls. Search by a symptom, setting name or original key. **Auto** uses the emulator default. **Use main setting** removes a game-specific choice. The engine is automatic. Older Box64 profile entries are ignored because the upstream Android release ships only a probe for the x86 guest. **Save settings** backs up preferences. **Save Data** on Home backs up game progress.

Select **Settings → Play style**. The new default takes effect on the next game launch. Individual game settings have priority.

| Play style | When to use it | Target |
| --- | --- | --- |
| Balanced | Start here | 720p, latest ready frame |
| Cooler | Try when the phone warms up | 540p, frames in order |
| Compatibility | Try for visual glitches | 720p, frames in order, extra buffer copies and direct memory access off |

These are display targets. Games can use their own internal resolution. All three presets enable the pipeline cache and leave shader dumps off. The two memory options changed by Compatibility can also be adjusted in Advanced settings.

PPSS44 pairs Android drivers such as [Turnip Gen8 V41](https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/tag/v27-r4) with the Android engine from [Bachata S4 v0.2.8](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8). It runs in a separate process and draws directly to the Android screen. An existing imported V41 stays installed. Maxiboost ON (CUSA15000) uses V41 automatically in place of the older bundled Gen8 presets and the initial Snapdragon 8s Gen 4 default. Other selected driver packages take priority. For this game the first attempt uses Bachata's performance settings. On eligible devices a crash before the first picture can switch once to the other v0.2.8 engine with a compatible driver, without changing the saved selection. The Linux path uses [Gen8 v5](https://github.com/JICA98/bachata-s4-drivers/releases/tag/gen8-v5) for recovery. Other games with Linux drivers retain the legacy runtime. Game support still varies.

## Save Data

Make a save inside the game once, close the game and select its tile. Open **Save Data**.

- **Back up game** copies the current progress. Tap that copy and choose **Export ZIP** to keep it outside the app.
- **Import ZIP** adds a local copy. Review its game ID, tap the copy, choose **Restore** and confirm. Restoring replaces all slots for that game and backs up the previous progress first.
- To undo, restore the previous backup. Check progress in the game before deleting any copy. Export important backups before uninstalling.

Restore supports PPSS44 whole-game archives and matching Bachata Save Manager v1 archives for the same local user. A matching ID cannot guarantee in-game compatibility. Encrypted console saves and automatic region conversion are unsupported. Archives are limited to 256 MiB compressed, 512 MiB unpacked and 4,096 entries.

## Build from source

[Android workflow](.github/workflows/android.yml) runs the tests on Ubuntu, checks out the [pinned Bachata source](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47), applies [the integration changes](integration/overlay.py) and compiles the Android project and its JNI libraries. The default build takes the native runtime and host libraries from the [Bachata v0.1.8](https://github.com/JICA98/Bachata-S4/releases/tag/v0.1.8) and [v0.2.8](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8) releases after verifying [both SHA-256 values](scripts/upstream.sh). No upstream DEX or signing key is reused. The guest engines must pass architecture, size and launch protocol checks. [Upstream ARM64 source](https://github.com/zenithblue-oss/shadps4-arm64).

For a local unsigned build use a clean checkout with Git, Git submodules, a JDK 17, Node 22, Python 3, curl, Android command-line tools and `ANDROID_HOME` configured. Network access is required to build.

```sh
bash scripts/check.sh
bash scripts/assemble.sh
python3 scripts/verify.py build/PPSS44-unsigned.apk
```

To compile the original 0.1.7 native baseline from pinned sources as the compatibility runtime, use **Actions → PPSS44 standalone Android → Run workflow → rebuild_core**. This uses [the Debian build script](scripts/build-runtime.sh) and the same Android assembly and verification steps. The signed release is restricted to the main branch of this repository.

## Signing and updates

The signing job uses GitHub’s built-in workflow token. No custom repository variables or secrets are required. The first release creates an independent PPSS44 Android signing identity. Subsequent releases check its public certificate fingerprint against earlier releases. The APK signature, alignment, runtime inventory and file digests are checked before publishing.

**Maintainers must keep the signing backup draft unpublished.** It contains the private key and its password together. Anyone with push access can read the draft and sign updates. Restrict write access and review workflow changes carefully. Deleting the draft can break future updates.

## Credits and licensing

PPSS44 is an independent project. It has no affiliation with Sony or PPSSPP. See [COPYING](COPYING), the [upstream Android runtime notices](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/NOTICE.android-runtime.md), [component versions](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/runtime/locks/components.lock.json), [licenses](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47/LICENSES) and [Mesa Turnip notice](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/android/BachataS4/app/src/playstore/assets/licenses/mesa-turnip-gen8-NOTICE.txt).
