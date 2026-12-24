"""Package our new PS4 binary with the ABI-matched dependencies from PPSS44 0.2.16."""
import io
import json
import re
import sys
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import release_catalog
import verify
import package_skin

SUPPORT = "241269399a2cebe2bb81ae7028c45ff825fb467b70fbf1b57c8621e5c70a5425"
CORE = "host/shadps4-arm64-fex"
NEEDED = "usr/share/bachata/shadps4-arm64-fex-needed.txt"
REV = "7f3b198189cc1522f06084f3b25909c9a57de598"

def digest(data):
    return sha256(data).hexdigest()

def host_files(apk):
    manifest = apk.read("assets/runtime/manifest.json")
    bundle = apk.read("assets/runtime/runtime.zip")
    verify.check(digest(manifest) == verify.MANIFEST and digest(bundle) == verify.BUNDLE,
                 "Unexpected support bundle")
    with ZipFile(io.BytesIO(bundle)) as old:
        for item in json.loads(manifest)["files"]:
            name = item["path"]
            if name.startswith(("lib64/", "lib/x86_64-linux-gnu/", "bin/", "host/fexcore-")):
                continue
            if name in (CORE, NEEDED, "host/box64", "usr/share/bachata/shadps4-needed.txt"):
                continue
            data = old.read(name)
            verify.check(digest(data) == item["sha256"], name)
            yield name, data

def assets(source, android):
    verify.check(digest(source.read_bytes()) == SUPPORT, "Wrong support package")
    app = android / "app/src/main"
    with ZipFile(source) as apk:
        release_catalog.verify(apk)
        for name in apk.namelist():
            if name.startswith(("assets/drivers/", "assets/licenses/")) and not name.endswith("/"):
                dest = app / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(apk.read(name))
        catalog = release_catalog.CATALOG
        data = package_skin.settings(catalog, apk.read(catalog))
        (android / "core/runtime/src/main/resources" / catalog).write_bytes(data)
        jni = android / "core/runtime/src/main/jniLibs/arm64-v8a"
        jni.mkdir(parents=True, exist_ok=True)
        for lib in ("libbachata_host_loader.so", "libXss.so", "libxkbcommon.so"):
            key = "lib/arm64-v8a/" + lib
            if key in apk.namelist():
                (jni / lib).write_bytes(apk.read(key))
        return dict(host_files(apk))

def bundle(files, core, android):
    verify.check((core/"revision").read_text().strip() == REV, "Unexpected ARM64 sources")
    binary = core / "shadps4-arm64-fex"
    data = binary.read_bytes()
    verify.require_engine(data)
    dynamic = subprocess.check_output(["readelf", "-d", binary], text=True)
    needed = sorted(set(re.findall(r"\(NEEDED\).*?\[(.*?)\]", dynamic)))
    verify.check(needed and needed == sorted((core / "needed.txt").read_text().splitlines()),
                 "Engine dependencies changed")
    for dep in needed:
        verify.check("host/"+dep in files, "Missing ARM64 dependency " + dep)
    files[CORE] = data
    files[NEEDED] = ("\n".join(needed)+"\n").encode()
    files["usr/share/ppss44/core-revision"] = (REV + "\n").encode()
    listing = [dict(path=n, size=len(b), sha256=digest(b)) for n,b in sorted(files.items())]
    identity = digest(json.dumps(listing, sort_keys=True).encode())[:16]
    # Existing Android installer identifies its Linux host root by this prefix.
    manifest = dict(schemaVersion=2, protocolVersion=1,
                    runtimeVersion="box64-ppss44-fex-"+identity, files=listing)
    folder = android / "app/src/main/assets/runtime"
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"manifest.json").write_text(json.dumps(manifest, indent=2))
    with ZipFile(folder/"runtime.zip", "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=5)
    loader = android / "core/runtime/src/main/jniLibs/arm64-v8a/libbachata_host_loader.so"
    verify.runtime((folder/"manifest.json").read_bytes(), (folder/"runtime.zip").read_bytes(), loader.read_bytes())

if __name__ == "__main__":
    source, core, android = map(Path, sys.argv[1:])
    bundle(assets(source, android), core, android)
