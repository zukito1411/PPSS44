<img src="app/assets/logo.png" alt="PPSS44" width="80">

# PPSS44 for Android · 0.3

An experimental, standalone PS4 emulator for ARM64 phones running Android 12 or later. The build compiles a modified shadPS4 and FEXCore from source. The Android package uses `space.co.ppss44.integrated` and the existing PPSS44 signer. Games, firmware and saves are not included.

[Android builds](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml) · [Published APKs](https://github.com/zukito1411/PPSS44/releases) · [Separate owner edition](OWNER-EDITION.md)

## Start here

1. Back up your saves before updating. Install a signed `PPSS44-0.3.*-arm64.apk` from Releases when available.
2. Choose **Add a game → Play from folder** and select the folder holding `eboot.bin` and `sce_sys`. For Maxiboost ON this might be `PS4/CUSA15000`. The first link checks the folder. Starting a linked game checks boot files without repeating the archive scan. Direct access uses Android’s broad All files access permission. Importing a copy is also available.
3. Start with **Settings → Performance → Optimized** and **Graphics → Auto**. Leave the phone driver selected initially. The app keeps your driver choice when you switch modes. For a game-specific choice, select its tile and open **Options → Graphics driver**.
4. Save in the game and close it before using **Save Data** to back up, import, export or restore a ZIP. Importing a backup and restoring it are separate steps. Restore checks the game ID and backs up current progress before replacement.

![PPSS44 performance settings](docs/previews/performance.jpg)

## What changes

| Starting mode | CPU scheduling | Extra graphics buffer | Memory reuse |
| --- | --- | --- | --- |
| Balanced | Prefer a smaller group of fast cores if available | Off | Lower |
| Optimized (default) | All cores allowed by Android | Off | Normal |
| Performance | All allowed cores | Requested | Higher if enough RAM is available |

The three switches can be changed separately. Choices apply at the next launch. **Picture** sets the requested screen size and timing. **Emulator → PS4 settings** contains per-setting controls. Explicit frame timing takes priority over the chip profile.

- The CPU limit is applied inside the game process before worker threads start. With eight allowed cores, Balanced tries to use the top six by capacity or maximum frequency. On devices that hide this information or reject affinity, Android continues scheduling normally.
- Extra buffering requests one additional Vulkan swapchain image within the driver’s limits. It may reduce stalls or increase input delay. Android controls GPU core allocation.
- Extra memory increases host allocator reuse. It needs at least 7,680 MiB of reported total RAM and 3,072 MiB available. It leaves emulated PS4 memory unchanged. Low-memory status or less than 2,048 MiB available also disables the extra buffer. Severe heat at launch uses the reduced CPU policy and suspends both extras. These checks run at startup and preserve your saved preferences.
- Mesa’s disk shader cache limit is 256 MiB, 512 MiB or 1 GiB depending on mode and pressure. Only compatible drivers use this limit.

![PPSS44 graphics settings](docs/previews/graphics.jpg)

**Auto** requests Mailbox timing on Qualcomm Adreno and FIFO on Arm Mali by checking the actual Vulkan vendor. The manual family options restrict this change to that family. Off preserves the configured timing. The engine falls back to supported presentation modes.

If you hear game audio and see a moving FPS counter over a black screen, the game may be running without a visible picture. Stop the game, open **Options → Graphics driver** on its tile, then choose **Use phone driver via Vortek** or **Add driver ZIP → Select**. Start the game again. A game-specific choice takes priority over the global driver. This does not require reimporting the game.

Under **Graphics → Install or choose a driver**, choose the phone driver via Vortek, a bundled option or a trusted compatible Turnip ZIP. Select the driver after installation. Six bundled Linux ARM64 packages include Turnip gen8 and PanVK V4. A driver’s name or version alone cannot establish compatibility. Linux ARM64 (glibc) drivers load directly. On Adreno, experimental Android Turnip (Bionic) support uses the Vortek bridge and AdrenoTools. The installer checks the package format. Only install drivers you trust since they run native code. The local installer test accepted Turnip Gen8 V41. Loading it on a physical GPU and Maxiboost ON gameplay remain unverified. PS5 and frame generation are outside this build.

## Build and verify

Use a fresh checkout. The [workflow](.github/workflows/android.yml) builds the ARM64 core on Debian trixie, caches it by source inputs, packages the app on Ubuntu and verifies the APK before and after signing on main. The first native compile may take a while. Signing checks the release certificate against the published PPSS44 0.2.16 certificate. A missing key stops release. No new credentials are generated.

```sh
# On Linux with Docker, JDK 17, Node, Python 3, g++, curl and Android SDK command-line tools
bash scripts/check.sh
docker run --rm -v "$PWD:/src" -w /src debian:trixie bash scripts/build-core.sh
bash scripts/assemble.sh
python3 scripts/verify.py build/PPSS44-unsigned.apk
# Optional Chromium checks with Playwright installed
python3 tests/power_viewport.py build/engine/android/BachataS4/app/src/main/assets
```

The unsigned file is an intermediate artifact. The main release job signs only PPSS44. The [manual owner workflow](.github/workflows/owner.yml) is isolated and retains its original official-signature requirement.

### Source and attribution

- [PS4 core and Vulkan renderer](https://github.com/The412Banner/Bachata-S4/tree/7f3b198189cc1522f06084f3b25909c9a57de598) with the upstream Mali compatibility changes, [FEXCore](https://github.com/FEX-Emu/FEX/tree/f2b679f6028ce1c38875233aecfcf5d3f8ebecec) and PPSS44’s [native changes](native/integrate.py).
- [Android frontend base and protocol](https://github.com/The412Banner/Bachata-S4/tree/e688ce36b5a8c7339c2619b3b29f171ca933ed47) plus the [PPSS44 integration](integration/overlay.py). The installer and runtime service use the embedded ARM64/FEX engine.
- [PPSS44 0.2.16](https://github.com/zukito1411/PPSS44/releases/tag/android-v0.2.16) supplies checksum-pinned Linux support files, the matching loader and Vortek client, notices, drivers and the [v0.2.8](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8) PS4 settings catalog. [Packaging](scripts/handheld.py) discards the old engine, Box64 executable, x86 libraries and probes. It checks the new engine’s dependencies and creates an installation identity from the new inventory. The original 95 setting identifiers and values are retained with simpler descriptions. The public core may ignore newer settings.
- See [COPYING](COPYING) and upstream licenses. PPSS44 is independent of Sony and PPSSPP.

The previews show the dashboard rendered in Chromium. A successful build and UI tests cannot establish gameplay, FPS, driver stability or sustained thermals. Check those separately on an ARM64 phone.
