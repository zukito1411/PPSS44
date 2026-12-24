"""Use the verified release's data files with PPSS44's source-built interface."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import json
import sys

from bionic import apk_sha

CATALOG = "runtime-settings/shadps4.json"
CATALOG_SHA = "6b728651d689504802df6d65d5f466a68c9bda2fa2625df598dab04601415701"
INDEX = "assets/drivers/catalog.json"
V41 = "Turnip_Gen8_V41.zip"
V41_SHA = "7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906"


def require(ok, name):
    if not ok:
        raise ValueError("Invalid release data: " + name)


def setting_catalog(apk):
    raw = apk.read(CATALOG)
    require(sha256(raw).hexdigest() == CATALOG_SHA, CATALOG)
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


def drivers(apk):
    paths = sorted(n for n in apk.namelist() if n.startswith("assets/drivers/") and n.endswith(".zip")
                   and n != "assets/drivers/" + V41)
    require(len(paths) == len(set(paths)) == 11, "driver count")
    for path in paths:
        require(len(PurePosixPath(path).parts) == 3, path)
        yield entry(PurePosixPath(path).name, apk.read(path), apk.read(path+".sha256").decode().split()[0])


def verify(apk):
    setting_catalog(apk)
    expected = list(drivers(apk)) + [entry(V41, apk.read("assets/drivers/"+V41), V41_SHA)]
    require(json.loads(apk.read(INDEX)) == expected, INDEX)
    require(len({d["sha256"] for d in expected}) == len(expected), "duplicate driver")
    require(len([n for n in apk.namelist() if n.startswith("assets/licenses/mesa-")]) >= 11, "notices")
    print("Verified Bachata S4 0.2.8 PS4 catalog, 11 bundled drivers and PPSS44 V41.")


def stage(source, android, v41):
    require(sha256(source.read_bytes()).hexdigest() == apk_sha, "release APK")
    app = android / "app/src/main"
    with ZipFile(source) as apk:
        catalog = setting_catalog(apk)
        index = list(drivers(apk))
        extra = v41.read_bytes()
        index.append(entry(V41, extra, V41_SHA))
        for name in apk.namelist():
            if not name.startswith(("assets/drivers/", "assets/licenses/")) or name.endswith("/"):
                continue
            require(".." not in PurePosixPath(name).parts, name)
            target = app / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(apk.read(name))
        (app / "assets/drivers" / V41).write_bytes(extra)
        (app / INDEX).write_text(json.dumps(index, indent=2) + "\n")
        (android / "core/runtime/src/main/resources" / CATALOG).write_bytes(catalog)


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
