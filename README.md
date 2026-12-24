<img src="app/assets/logo.png" alt="PPSS44" width="104">

# PPSS44

A landscape Android emulator for ARM64 phones. The standalone APK combines a console-style home screen, touch and controller navigation, quick settings and ZIP save backups with the PS4 settings catalog, driver packages and both ARM64 engines from [Bachata S4 v0.2.8](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8). The Android interface is built from the public 0.1.7 source with PPSS44 changes.

[Android releases](https://github.com/zukito1411/PPSS44/releases/latest) · [Build status](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml)

## Start playing

1. Use an ARM64 device running Android 12 or newer. Install the `PPSS44-…-arm64.apk` release. Keep your original app and save backups while testing. PPSS44 uses separate storage.
2. Tap **Add a game → Play from folder**. Use the Android file picker to choose the extracted game folder containing `eboot.bin` and `sce_sys/param.sfo`, such as `PS4/CUSA15000`. Choose **Use this folder**. Keep the folder on your phone or SD card.
3. If Android asks for **All files access**, granting it lets PPSS44 read and write shared storage beyond the chosen folder. The engine needs direct file paths. You can decline and choose **Import a copy or manage games → Add Game → Copy folder** instead. Package files still require **Import PKG**.
4. Select the game tile and tap **Start**. On first use, let setup finish, tap the arrow and choose a graphics driver. You can continue with System. Installing a driver and selecting it are separate steps.

Direct play checks the game ID and walks every subfolder only when you link or relink a game. Start checks the title and boot file, then opens the original folder. It opens each file, checks its size and reads the first and last bytes of nonempty files. This detects unreadable files without copying the game. It cannot prove the game is complete or find damage in the middle of an archive. Saves, reports, settings and the installed engine still use app storage. A linked game takes priority over an existing imported copy with the same ID. The app keeps both. **Options → Remove link** forgets the location and shows the imported copy again if it exists. If you move a game, use **Choose folder again**. Cloud folders and protected Android folders are unsupported.

Both PS4 engines and the bundled drivers ship in the APK. Games, firmware and personal saves are separate. This is an experimental build. Compatibility and speed depend on the game, the device and its driver.

## Settings

Open **Settings → PS4 settings** for global preferences. For one title, open its tile and choose **Options → Game settings**. Search the PS4 catalog by name or key. The 95 definitions include 89 shared settings, five global paths or lists and one game-only shader option. **Use main setting** clears a game override. Changes take effect at the next launch.

**Performance** has Default, Safe, Performance and Custom FEX CPU presets. Default tracks code changes and uses 5,000 instructions per block. Safe uses stricter memory ordering. Performance disables code tracking, which can cause instability. ZeroFG offers 2×, 3× and 4× frame generation. Leave it off if the GPU is already busy. Actual output depends on the phone and game.

**Load settings** accepts version 1 profiles with supported PS4, FEX and ZeroFG fields. It keeps this device’s driver, controller assignments, touch layout and local paths. **Save settings** exports preferences. **Save Data** on Home backs up game progress.

### Graphics drivers

Open **Settings → Graphics drivers** for all games or **Options → Graphics driver** for a specific game. Install a bundled driver offline, import a trusted ZIP, or use **Check for drivers** to query additional releases. Select an installed driver to use it. Match the GPU family to your device. A package appearing here does not establish hardware compatibility.

| Selection | Host | Examples |
| --- | --- | --- |
| System or Android Bionic driver | Native Bionic | Turnip Gen8 V36, 27.0 Bionic, Vauzi 3.8, PPSS44 V41 |
| Linux ARM64 driver | glibc | Turnip Gen8 v5, mojo 25.0 or 26.1 v2, 27.0 glibc, PanVK V4 for compatible Mali devices |
| System via Vortek | glibc | Experimental Vulkan transport |

The manager remembers a selection for each host. **Use global driver** clears a game's override. **Use phone driver** explicitly selects System even if the global setting is Turnip. Missing drivers require a new selection or reinstallation. No title, including Maxiboost ON, silently switches drivers after a crash. Previously installed drivers and saved choices are retained.

### Optional PPSS44 presets

Open **Settings → Play style** for shortcuts. New installs use the emulator defaults until you apply a preset. **Reset preset values** clears the global keys listed below, including any manual changes to those keys. Game overrides are preserved.

| Play style | When to use it | Target |
| --- | --- | --- |
| Balanced | Start here | 720p, latest ready frame |
| Cooler | Try when the phone warms up | 540p, frames in order |
| Compatibility | Try for visual glitches | 720p, frames in order, extra buffer copies and direct memory access off |

The presets request fullscreen, SDL audio, pipeline caching and no shader dumps. The Android runtime enforces compatibility constraints including pipeline caching and FEX buffer copying. Games can use their own internal resolution.

### Scope and verification

PPSS44 retains its landscape launcher, direct folder access and save tools. The build verifies the [release APK digest](scripts/upstream.sh), [stages the original catalog and 11 driver packages](scripts/release_catalog.py), adds [Turnip V41](https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/tag/v27-r4), then compiles the Android UI from source. It does not import the release app’s DEX. It does not reproduce the entire v0.2.8 frontend, including PS5, LSFG DLL setup, Adreno Turbo, the patch repository or community services.

Before relying on a device, check a folder launch and an imported game, switch between the system driver and a compatible custom driver, then verify the per-game override and reset. Check the launch log for the selected driver, runtime, CPU preset and frame generation mode. A successful APK build cannot establish game compatibility, frame timing or thermal performance.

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

To compile the original 0.1.7 native baseline from pinned sources as the base runtime payload, use **Actions → PPSS44 standalone Android → Run workflow → rebuild_core**. This uses [the Debian build script](scripts/build-runtime.sh) and the same Android assembly and verification steps. Branches under `ppss44/` build and verify an unsigned APK. Only `main` can sign and publish a release.

## Signing and updates

The signing job uses GitHub’s built-in workflow token. No custom repository variables or secrets are required. The first release creates an independent PPSS44 Android signing identity. Subsequent releases check its public certificate fingerprint against earlier releases. The APK signature, alignment, runtime inventory and file digests are checked before publishing.

**Maintainers must keep the signing backup draft unpublished.** It contains the private key and its password together. Anyone with push access can read the draft and sign updates. Restrict write access and review workflow changes carefully. Deleting the draft can break future updates.

## Credits and licensing

PPSS44 is an independent project. It has no affiliation with Sony or PPSSPP. See [COPYING](COPYING), the [upstream Android runtime notices](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/NOTICE.android-runtime.md), [component versions](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/runtime/locks/components.lock.json), [licenses](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47/LICENSES) and [Mesa Turnip notice](https://github.com/The412Banner/Bachata-S4/blob/e688ce36b5a8c7339c2619b3b29f171ca933ed47/android/BachataS4/app/src/playstore/assets/licenses/mesa-turnip-gen8-NOTICE.txt).
