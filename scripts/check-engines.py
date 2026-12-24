"""Reject probe executables posing as launchable guest engines before Gradle runs."""
from pathlib import Path
import sys
from zipfile import ZipFile
import json

root = Path(sys.argv[1])
manifest = json.loads((root / "manifest.json").read_bytes())
print("Runtime", manifest["runtimeVersion"], "protocol", manifest["protocolVersion"], "schema", manifest["schemaVersion"])
if manifest["protocolVersion"] != 1 or manifest["schemaVersion"] != 2:
    raise ValueError("Incompatible Android session protocol")
with ZipFile(root / "runtime.zip") as z:
    paths = set(z.namelist())
    targets = {"host/shadps4-arm64-fex": 183, "modern/host/shadps4-arm64-fex": 183}
    if "bin/shadps4" in paths or z.read(next(iter(targets))) == z.read("modern/host/shadps4-arm64-fex"):
        raise ValueError("Expected distinct ARM64 engines without an x86 probe")
    for path in sorted(paths):
        if path in targets or path.endswith("/box64") or ("shadps4" in path.lower() and z.getinfo(path).file_size > 100000):
            print(path, z.getinfo(path).file_size, "bytes")
    for path, machine in targets.items():
        elf = z.read(path)
        if len(elf) < 1000000 or elf[:5] != b"\x7fELF\x02" or int.from_bytes(elf[18:20],"little") != machine:
            raise ValueError(f"Missing full emulator in {path}")
        for option in [b"--bachata-socket", b"--bachata-storage-root", b"--override-root", b"BACHATA/1"]:
            if option not in elf:
                raise ValueError(f"{path} missing {option.decode()}")
        print("Verified engine and launcher arguments", path)
    for dep in ["host/libvulkan.so.1","host/ld-linux-aarch64.so.1","host/lib/libvulkan_vortek.so","host/libc.so.6"]:
        if dep not in paths or "modern/"+dep not in paths:
            raise ValueError("Runtime missing "+dep)
