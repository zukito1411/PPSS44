"""Validate the independently signed PPSS44 APK and its matched ARM64 runtime."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import prepare_bionic
from zipfile import ZipFile

import release_catalog

MANIFEST = "3839c6bb18a9819e418ebbadd2975b74032ecb895f33c1c13f75e02b5526ce91"
BUNDLE = "08fbd4236a895c79fae5211bfdcb2c49ba4e4cd69561c8846dc58d3895194f2a"
LOADER = "9e6c4c1dba606b7d0d1342880f7ef9b5b1f421db0c74a230b2921fd858ee6445"
CLIENT = "ab7329c4b445a4abd9b9af91b8148e1ca41464fa"
SERVER = "e113da42beefc39c69c8944b27c19c3703bfa856"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def arm64(blob, name):
    check(blob[:6] == b'\x7fELF\x02\x01' and blob[18:20] == b'\xb7\x00', name)


def require_engine(core):
    arm64(core, "ARM64 core")
    for token in (b"PPSS44/handheld-v1", b"PPSS44_GPU_FAMILY", b"PPSS44_GPU_QUEUE", b"PPSS44_CPU",
                  b"FEX_MAXINST", b"FEX_SMCCHECKS", b"--override-root", b"--bachata-storage-root",
                  b"--bachata-socket", b"BACHATA/1"):
        check(token in core, "Missing PS4 launch capability " + token.decode())
    check(len(core) > 20_000_000, "Incomplete PS4 engine")


def runtime(manifest, bundle, loader):
    check(sha256(loader).hexdigest() == LOADER, "ARM64 host loader differs")
    data = json.loads(manifest)
    identity = sha256(json.dumps(data["files"], sort_keys=True).encode()).hexdigest()[:16]
    check(data["runtimeVersion"] == "box64-ppss44-fex-" + identity, "Wrong runtime identity")
    check(data["schemaVersion"] == 2 and data["protocolVersion"] == 1, "Session protocol")
    arm64(loader, "ARM64 loader")
    with ZipFile(BytesIO(bundle)) as z:
        entries = data["files"]
        paths = {f["path"] for f in entries}
        check(len(entries) == len(paths) == len(z.infolist()) and paths == set(z.namelist()), "inventory")
        for rec in entries:
            blob = z.read(rec["path"])
            check(len(blob) == rec["size"] and sha256(blob).hexdigest() == rec["sha256"], rec["path"])
        for path in ("host/shadps4-arm64-fex", "host/lib/libvulkan_vortek.so", "host/libvulkan.so.1"):
            arm64(z.read(path), path)
        require_engine(z.read("host/shadps4-arm64-fex"))
        check(z.read("usr/share/ppss44/core-revision").strip() == b"7f3b198189cc1522f06084f3b25909c9a57de598", "PS4 source revision")
        check(not {"bin/shadps4", "host/box64"} & paths, "Unexpected legacy launcher")
        check(all("host/" + name in paths for name in
                  z.read("usr/share/bachata/shadps4-arm64-fex-needed.txt").decode().splitlines()), "Missing dependency")
        source = z.read("usr/share/bachata/vortek/SOURCE.txt").decode().splitlines()
        check("revision=" + CLIENT in source and "server_revision=" + SERVER in source, "Vortek source pair")
        check(CLIENT.encode() in z.read("host/lib/libvulkan_vortek.so"), "Vortek client")
        check(z.read("host/vulkan/icd.d/vortek.json"), "Vortek ICD")
        print("Verified", len(entries), "ARM64 runtime files, protocol 1, Vortek and FEX.")


def verify(path):
    with ZipFile(path) as apk:
        names = set(apk.namelist())
        check(len(names) == len(apk.infolist()) and apk.testzip() is None, "APK contents")
        for file in ("index.html", "home.css", "profile.js", "logo.png", "ppss44-default.json"):
            check(apk.read("assets/" + file), file)
        js = apk.read("assets/home.js")
        check(b"officialHome" not in js and b"launchChoice" not in js and b"viewport" in js,
              "Expected in-app launch and native viewport")
        check(all(item in js for item in (b"powerPanel", b"optimized", b"performance", b"adreno", b"mali")), "Missing tuning UI")
        xml = apk.read("AndroidManifest.xml")
        for item in ("space.co.ppss44.integrated", "com.bachatas4.android.DeckActivity",
                     "com.bachatas4.android.NativePlayerActivity", ":native_ps4",
                     "com.bachatas4.android.service.EmulationService"):
            check(item.encode() in xml or item.encode("utf-16le") in xml, item)
        for abi in ("libbachata_native_runtime.so", "libppss44_modern_loader.so"):
            check("lib/arm64-v8a/" + abi not in names, "Unexpected second host")
        for name in prepare_bionic.LIBS:
            prepare_bionic.check_engine(name, apk.read("lib/arm64-v8a/" + name))
        check("assets/licenses/gen4-runtime/SOURCE.txt" in names, "Missing Gen4 notices")
        for name in ("liblumen_android_dashboard.so", "liblumen_android_ps5.so"):
            check("lib/arm64-v8a/" + name not in names, "Unexpected companion binary")
        dex = [apk.read(n) for n in names if re.fullmatch(r"classes\d*\.dex", n)]
        for cls in ("com/bachatas4/android/DeckActivity", "com/bachatas4/android/GameBoot",
                    "com/bachatas4/android/service/EmulationService", "space/co/ppss44/BootPlan",
                    "space/co/ppss44/PowerPlan", "space/co/ppss44/PhoneTuning",
                    "com/bachatas4/android/runtime/vortek/AndroidTurnip",
                    "com/bachatas4/android/NativePlayerActivity", "it/gssoft/lumenemu/spike/RuntimeActivity",
                    "org/libsdlgen4/app/SDLActivity", "org/libsdlgen4/app/SDLControllerManager",
                    "com/bachatas4/android/runtime/process/RuntimeProcessLauncher"):
            check(any(("L" + cls + ";").encode() in blob for blob in dex), cls)
        check(any(CLIENT.encode() in blob for blob in dex), "Vortek server expects a different client")
        check(b"turnip_unavailable" in apk.read("lib/arm64-v8a/libbachata_vortek_server.so"), "Android Turnip loader")
        for name in ("bachata_vortek_server", "winlator", "hook_impl", "main_hook"):
            arm64(apk.read("lib/arm64-v8a/lib" + name + ".so"), name)
        release_catalog.verify(apk, handheld=True)
        runtime(apk.read("assets/runtime/manifest.json"), apk.read("assets/runtime/runtime.zip"),
                apk.read("lib/arm64-v8a/libbachata_host_loader.so"))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
