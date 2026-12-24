<img src="app/assets/logo.png" alt="PPSS44" width="88">

# PPSS44 · Bachata S4 v0.2.8

This branch reworks the [original Bachata S4 GitHub release](https://github.com/JICA98/Bachata-S4/releases/tag/v0.2.8) in place. It builds one **unsigned APK for the Bachata owner**. Older PPSS44 releases use a different engine or identity. The owner build keeps `com.bachatas4.android.github`, version code `26121411` and version name `0.2.8`. It needs the official release signature before it can be installed and tested.

[Owner handoff and test plan](docs/OWNER.md) · [Build artifacts](https://github.com/zukito1411/PPSS44/actions/workflows/android.yml) · [Comparison script](scripts/compare.py)

![PPSS44 home on a landscape phone](docs/previews/home.jpg)

The original [PPSS44 tile rail, wave and logo](https://github.com/zukito1411/PPSS44/tree/5154359713a51f07f9565f6f1759a6d96832d3ef/app/assets) are wired to the existing game's library, file picker and launch view model. The home page runs locally. No external emulator, download at launch or new app permission is required. The dashboard uses touch, the D-pad, the left stick, A/B, L1/R1 and Start. A disabled Android WebView leaves the native home available.

| Game options | Settings |
| --- | --- |
| ![Game actions](docs/previews/game.jpg) | ![Play tab](docs/previews/settings.jpg) |
| **First launch after setup** | **Settings guide** |
| ![Empty library](docs/previews/first-launch.jpg) | ![Guide](docs/previews/guide.jpg) |

Previews show the actual packaged HTML and CSS rendered in Chromium with sample library metadata. No game, cover pack, progress file or sample library is bundled. Native settings, drivers, dialogs and game detail screens use the upstream Compose code with a shared PPSS44 color palette and updated wording. Other theme choices remain available.

## Reproduce the owner build

Use Linux, JDK 21, Node.js 22, Python 3.12, curl, Android SDK build tools 36.0.0 and platform 35. Set `ANDROID_HOME` to the SDK root. The assembly script can install the SDK packages if the Android command-line tools and accepted licenses are already present.

```sh
bash scripts/check.sh
bash scripts/assemble.sh
python3 -m pip install playwright==1.56.0
python3 -m playwright install --with-deps --only-shell chromium
apk=build/owner/PPSS44-0.2.8-owner-unsigned.apk
python3 tests/home_viewport.py "$apk"
python3 tests/dashboard.py "$apk" build/owner/previews
```

The script verifies the release APK hash, its public certificate fingerprint and Apktool 3.0.3. It modifies presentation resources and a fixed set of UI classes, assembles the dashboard with D8, restores the original binary manifest and payload, then aligns and compares the unsigned output with the original. The first run requires network access. For an offline assembly, prepopulate `build/bachata-0.2.8.apk` and `build/apktool-3.0.3.jar` and install the SDK packages first. The separate Node test accepts a pinned local `DOM_LIB`.

Each push to `main` or `ppss44/**` runs the owner workflow. It produces the APK, SHA256SUMS, comparison JSON, handoff and dashboard screenshots in one Actions artifact. ZIP timestamps can vary between builds. Compare the checksum supplied with that particular artifact. The workflow has read-only repository access, uses no signing secrets and does not publish unsigned APKs as installable releases. Earlier standalone source files remain for history and are outside this build.

## Project credits

The [Bachata S4 authors](https://github.com/JICA98/Bachata-S4), [PS4 ARM64 contributors](https://github.com/zenithblue-oss/shadps4-arm64) and [Bachata S5 contributors](https://github.com/JICA98/bachata-s5-core) retain their respective credits. See [the presentation notice](presentation/NOTICE.txt), [COPYING](COPYING) and the original notices in the APK.
