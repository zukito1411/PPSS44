"""Stage the newer Android ARM64 runtime independently and check its launch contract."""
from pathlib import Path
from zipfile import ZipFile
import io, json, sys, hashlib

def digest(data):
    return hashlib.sha256(data).hexdigest()

base = Path(sys.argv[2])
with ZipFile(sys.argv[1]) as apk:
    print("Modern payload", [p for p in apk.namelist() if p.startswith(('lib/arm64-v8a/', 'assets/runtime/'))])
    manifest = json.loads(apk.read("assets/runtime/manifest.json"))
    print("Modern runtime", manifest['runtimeVersion'], manifest.get('protocolVersion'), manifest.get('schemaVersion'))
    bundle = apk.read("assets/runtime/runtime.zip")
    loader = apk.read('lib/arm64-v8a/libbachata_host_loader.so')
    print("Matching loaders", loader == (base/'jniLibs/arm64-v8a/libbachata_host_loader.so').read_bytes())
    with ZipFile(io.BytesIO(bundle)) as engine, ZipFile(base/"assets-runtime/runtime.zip") as old:
        paths = set(engine.namelist())
        if set(d["path"] for d in manifest['files']) != paths:
            raise ValueError("Modern package has undeclared files")
        for record in manifest["files"]:
            name = record["path"]
            data = engine.read(name)
            if len(data) != record["size"] or digest(data) != record["sha256"]:
                raise ValueError("Bad native file "+name)
            if len(data) > 4_000_000 or 'shadps4' in name.lower() or 'vulkan' in name.lower():
                print("Modern file",name,len(data))
        print("Modern inventory",len(paths),"missing from old",len(paths-set(old.namelist())))
        print("Modern changed libraries", [n for n in sorted(paths) if n.startswith("host/") and
                (n not in old.namelist() or old.getinfo(n).CRC != engine.getinfo(n).CRC)])
        main = engine.read('host/shadps4-arm64-fex')
        for key in [b"--bachata-socket", b"--bachata-storage-root", b"--override-root", b"BACHATA/1"]:
            if key not in main: raise ValueError("Modern engine lacks "+key.decode())
        if manifest.get("protocolVersion") != 1 or manifest.get("schemaVersion") != 2:
            raise ValueError("Modern desktop control protocol mismatch")
        if main == old.read("host/shadps4-arm64-fex"):
            raise ValueError("Expected separate ARM64 implementations")
        print("Modern Android launch contract OK")
target = base/"modern"
target.mkdir(exist_ok=True)
(target/"runtime.zip").write_bytes(bundle)
(target/"manifest.json").write_text(json.dumps(manifest))
(base/"jniLibs/arm64-v8a/libppss44_modern_loader.so").write_bytes(loader)
