"""Use the verified release's data files with PPSS44's source-built interface."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import json
import sys

apk_sha = "484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f"

CATALOG = "runtime-settings/shadps4.json"
CATALOG_SHA = "6b728651d689504802df6d65d5f466a68c9bda2fa2625df598dab04601415701"
INDEX = "assets/drivers/catalog.json"

def require(ok, name):
    if not ok:
        raise ValueError("Invalid release data: " + name)


def setting_catalog(apk, handheld=False):
    raw = apk.read(CATALOG)
    require(sha256(raw).hexdigest() == ("b41f2ff2e904326d5c8f070aa00f4ba674fa6ce0b90776cb645a9d337d80eb68" if handheld else CATALOG_SHA), CATALOG)
    records = json.loads(raw)
    require(len(records) == len({rec["id"] for rec in records}) == 95, "setting count")
    return raw


def entry(name, data, expected):
    digest = sha256(data).hexdigest()
    require(digest == expected and len(data) < 32 * 1024**2, name)
    with ZipFile(BytesIO(data)) as package:
        metadata = json.loads(package.read("meta.json"))
        lib = package.read(metadata["libraryName"])
        require(metadata["schemaVersion"] == 1 and lib[:6] == b"\x7fELF\x02\x01"
                and lib[18:20] == b"\xb7\x00" and b"libc.so" in lib, name)
        linux = b"libc.so.6" in lib
        require(linux == (metadata.get("abi") == "linux-aarch64-glibc"), name + " ABI")
        panvk = metadata.get("backend") == "panvk-kbase"
        if panvk:
            require(linux and metadata["profile"] == "universal-kbase" and
                    metadata["libraryName"] == "libvulkan_panfrost.so", name + " PanVK")
        return dict(name=name, title=metadata["name"], sha256=digest, size=len(data),
                    host="GLIBC" if linux else "NATIVE", gpu="Mali" if panvk else "Adreno")


def drivers(apk, count):
    paths = sorted(n for n in apk.namelist() if n.startswith("assets/drivers/") and n.endswith(".zip")
                   )
    require(len(paths) == len(set(paths)) == count, "driver count")
    for path in paths:
        require(len(PurePosixPath(path).parts) == 3, path)
        yield entry(PurePosixPath(path).name, apk.read(path), apk.read(path+".sha256").decode().split()[0])


def verify(apk, handheld=False):
    setting_catalog(apk, handheld)
    expected = list(drivers(apk, 6))
    require(all(d["host"] == "GLIBC" for d in expected), "driver ABI")
    require(json.loads(apk.read(INDEX)) == expected, INDEX)
    require(len({d["sha256"] for d in expected}) == len(expected), "duplicate driver")
    require(len([n for n in apk.namelist() if n.startswith("assets/licenses/mesa-")]) >= 11, "notices")
    print("Verified Bachata S4 0.2.8 PS4 catalog, six Linux ARM64 drivers.")


def stage(source, android):
    require(sha256(source.read_bytes()).hexdigest() == apk_sha, "release APK")
    app = android / "app/src/main"
    with ZipFile(source) as apk:
        catalog = setting_catalog(apk)
        index = [d for d in drivers(apk, 11) if d["host"] == "GLIBC"]
        require(len(index) == 6, "Linux ARM64 packages")
        selected = {"assets/drivers/" + d["name"] + suffix for d in index for suffix in ("", ".sha256")}
        for name in apk.namelist():
            if name not in selected and (not name.startswith("assets/licenses/") or name.endswith("/")):
                continue
            require(".." not in PurePosixPath(name).parts, name)
            target = app / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(apk.read(name))
        (app / INDEX).write_text(json.dumps(index, indent=2) + "\n")
        (android / "core/runtime/src/main/resources" / CATALOG).write_bytes(catalog)


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
