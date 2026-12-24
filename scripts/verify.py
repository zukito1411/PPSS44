"""Validate the independently signed PPSS44 APK and its matched ARM64 runtime."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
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


def runtime(manifest, bundle, loader):
    for name, blob, expected in (("manifest", manifest, MANIFEST), ("runtime", bundle, BUNDLE),
                                 ("loader", loader, LOADER)):
        check(sha256(blob).hexdigest() == expected, "Wrong v0.1.7 " + name)
    data = json.loads(manifest)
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
        core = z.read("host/shadps4-arm64-fex")
        for option in (b"--override-root", b"--bachata-storage-root", b"--bachata-socket", b"BACHATA/1"):
            check(option in core, "FEX launcher mismatch")
        check(len(core) > 50_000_000, "Incomplete PS4 engine")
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
        xml = apk.read("AndroidManifest.xml")
        for item in ("space.co.ppss44.integrated", "com.bachatas4.android.DeckActivity",
                     "com.bachatas4.android.service.EmulationService"):
            check(item.encode() in xml or item.encode("utf-16le") in xml, item)
        for abi in ("libbachata_native_runtime.so", "libppss44_modern_loader.so"):
            check("lib/arm64-v8a/" + abi not in names, "Unexpected second host")
        dex = [apk.read(n) for n in names if re.fullmatch(r"classes\d*\.dex", n)]
        for cls in ("com/bachatas4/android/DeckActivity", "com/bachatas4/android/GameBoot",
                    "com/bachatas4/android/service/EmulationService", "space/co/ppss44/BootPlan",
                    "com/bachatas4/android/runtime/process/RuntimeProcessLauncher"):
            check(any(("L" + cls + ";").encode() in blob for blob in dex), cls)
        check(any(CLIENT.encode() in blob for blob in dex), "Vortek server expects a different client")
        for name in ("bachata_vortek_server", "winlator"):
            arm64(apk.read("lib/arm64-v8a/lib" + name + ".so"), name)
        release_catalog.verify(apk)
        runtime(apk.read("assets/runtime/manifest.json"), apk.read("assets/runtime/runtime.zip"),
                apk.read("lib/arm64-v8a/libbachata_host_loader.so"))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
