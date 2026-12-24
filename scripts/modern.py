"""Combine two distinct Android ARM64 engines in separate verified roots. No x86 probe."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED
import io, json, sys, hashlib

def digest(data):
    return hashlib.sha256(data).hexdigest()

base = Path(sys.argv[2])
assets = base/"assets-runtime"
records = []

def append(target, bundle, manifest, prefix):
    if (manifest.get('protocolVersion'), manifest.get('schemaVersion')) != (2 if prefix else 1, 2):
        raise ValueError("Incompatible Android control protocol")
    with ZipFile(bundle) as engine:
        names = {r['path'] for r in manifest['files']}
        if len(names) != len(engine.infolist()) or names != set(engine.namelist()):
            raise ValueError("Runtime has undeclared files")
        for record in manifest["files"]:
            name = record["path"]
            if name.startswith("/") or ".." in PurePosixPath(name).parts:
                raise ValueError("Invalid path in runtime")
            data = engine.read(name)
            if len(data) != record["size"] or digest(data) != record["sha256"]:
                raise ValueError("Bad native file "+name)
            # Only the ARM64 path is used in PPSS44. Exclude the fast-build probe,
            # Box64 translator and unused desktop guest libraries.
            if name in ("bin/shadps4", "host/box64") or name.startswith(("lib/x86_64-linux-gnu/","lib64/")):
                continue
            path = prefix + name
            records.append(dict(record, path=path))
            target.writestr(path, data)
        print("Verified upstream payload",manifest["runtimeVersion"],len(names))

with ZipFile(sys.argv[1]) as apk:
    loader = apk.read("lib/arm64-v8a/libbachata_host_loader.so")
    if digest(loader) != "d16a74d8912546dbaff0fb580861170aca887c989e6dad3f5007f3a01decfb11":
        raise ValueError("Unexpected modern glibc loader")
    (base/"jniLibs/arm64-v8a/libppss44_modern_loader.so").write_bytes(loader)
    primary = json.loads((assets/"manifest.json").read_bytes())
    modern = json.loads(apk.read("assets/runtime/manifest.json"))
    with ZipFile(assets/"merged.zip", "w", compression=ZIP_DEFLATED, compresslevel=5) as target:
        append(target, assets/"runtime.zip", primary, "")
        append(target, io.BytesIO(apk.read("assets/runtime/runtime.zip")), modern, "modern/")

(base/"jniLibs/arm64-v8a/libbachata_host_box64.so").unlink(missing_ok=True)
primary["files"] = records
primary["components"] = primary.get("components", []) + [
    {"name": "Bachata-S4-ARM64", "revision": modern["runtimeVersion"]}]
# The setup flow discovers installed bundles by this legacy prefix.
primary["runtimeVersion"] = "box64-ppss44-arm64-" + digest(json.dumps(records,sort_keys=True).encode())[:16]
(assets/"merged.zip").replace(assets/"runtime.zip")
(assets/"manifest.json").write_text(json.dumps(primary, indent=2))
