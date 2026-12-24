"""Offline checks for both the unsigned and signed PPSS44 GitHub builds."""
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import argparse
import os
import subprocess
from zipfile import ZipFile, ZIP_STORED

from package_skin import CATALOGS, HOME, NOTICE, SHELL, signature

# These two values are computed from the unmodified v0.2.8 GitHub APK.
PAYLOAD = "807ce83e05c789574d605f25c2b17baf486c16b075f63b8a0b66a4343c685cde"
CLASSES = "574844aac5471fe712be4f30356cf015d60c83e0f1ba35edc4480ada76d07c53"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def catalog_payload(data, count):
    rows = json.loads(data)
    check(len(rows) == count, "setting count")
    for row in rows:
        check(bool(row.pop("title").strip()) and len(row.pop("help")) >= 20, row["id"])
    return json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()


def payload_hash(apk):
    """Pin all non-UI files, including every machine-readable setting field."""
    digest = sha256()
    for name in sorted(apk.namelist()):
        if name in SHELL or name == "classes2.dex" or name.startswith("res/") or signature(name):
            continue
        if name in {"assets/ppss44/" + n for n in HOME}:
            continue
        if name in (NOTICE + "NOTICE.txt", NOTICE + "COPYING"):
            continue
        h = sha256()
        if name in CATALOGS:
            h.update(catalog_payload(apk.read(name), CATALOGS[name]))
        else:
            with apk.open(name) as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
        digest.update(name.encode() + b"\0" + h.digest())
    return digest.hexdigest()


def classes(dex):
    # Resolve class_def -> type_id -> string_id, so unused type references
    # cannot masquerade as existing application classes.
    def word(offset):
        return unpack_from("<I", dex, offset)[0]

    check(dex.startswith(b"dex\n") and word(32) == len(dex), "Invalid DEX")
    strings, types, count, defs = word(60), word(68), word(96), word(100)
    names = []
    for i in range(count):
        type_idx = word(defs + 32 * i)
        name_idx = word(types + 4 * type_idx)
        off = word(strings + 4 * name_idx)
        while dex[off] & 0x80:
            off += 1
        names.append(dex[off + 1:dex.index(b"\0", off + 1)])
    return sorted(names)


def verify(path):
    with ZipFile(path) as apk:
        names = set(apk.namelist())
        check(len(names) == len(apk.infolist()), "Duplicate APK entries")
        check(payload_hash(apk) == PAYLOAD, "Unexpected change to Bachata S4 runtime or settings")
        check(apk.getinfo("resources.arsc").compress_type == ZIP_STORED, "Resource compression")
        check(b"PPSS44" in apk.read(NOTICE + "NOTICE.txt") and apk.read(NOTICE + "COPYING"), "Notices")
        primary = apk.read("classes.dex")
        original = classes(primary)
        check(len(original) == 5256 and sha256(b"\n".join(original)).hexdigest() == CLASSES,
              "Android class inventory changed")
        helpers = classes(apk.read("classes2.dex"))
        required = {b"Lspace/co/ppss44/Wave;", b"LPpsDeck;", b"LPpsDeck$Bridge;"}
        check(required.issubset(helpers) and all(c in required or c.startswith(b"LPpsDeck$")
              for c in helpers), "Home UI or unexpected duplicate runtime classes")
        check(b"LPpsDeck;" in primary, "Home destination")
        for name in HOME:
            check(apk.read("assets/ppss44/" + name), name)
        check(b'id="sky"' in apk.read("assets/ppss44/index.html") and
              b".tile.chosen" in apk.read("assets/ppss44/home.css"), "PPSS44 tile UI")
        check(b"Lspace/co/ppss44/Wave;" in primary and b"Choose a graphics driver" in primary
              and b"PPSS44" in primary, "Missing dashboard changes")
        manifest = apk.read("AndroidManifest.xml")
        for text in ("com.bachatas4.android.github", "com.bachatas4.android.MainActivity",
                     "com.bachatas4.android.DirectLaunchActivity", "android.intent.category.LAUNCHER",
                     "com.bachatas4.android.service.EmulationService", ":native_runtime", ":ps5_runtime",
                     "com.bachatas4.android.github.diagnostics"):
            check(text.encode() in manifest or text.encode("utf-16le") in manifest, text)
        for text in ("space.co.ppss44.integrated", "android.permission.MANAGE_EXTERNAL_STORAGE"):
            check(text.encode() not in manifest and text.encode("utf-16le") not in manifest, text)
        print("Bachata S4 v0.2.8 verified. All 5,256 upstream classes present, "
              "17 native libraries, 11 drivers, runtime, patches and 114 setting definitions match.")


# Public SHA-256 fingerprint from apksigner verify --print-certs on the pinned
# v0.2.8 GitHub APK. No signing material is stored or generated here.
OWNER_CERT = "a1d6e9aa7b3ff5ae3354f082b133b4d37b156be8aeaf704b0bfaaaee625761ee"


def verify_signature(path, unsigned=False):
    tools = Path(os.environ["ANDROID_HOME"], "build-tools/36.0.0")
    subprocess.run([tools / "zipalign", "-c", "-P", "16", "4", path], check=True)
    result = subprocess.run([tools / "apksigner", "verify", "--print-certs", path],
                            capture_output=True, text=True)
    if unsigned:
        check(result.returncode != 0 and "ERROR: Missing META-INF/MANIFEST.MF" in result.stderr, "Expected an unsigned APK")
        return
    check(result.returncode == 0, "Invalid or missing owner signature")
    fingerprints = re.findall(r"^Signer #\d+ certificate SHA-256 digest: ([0-9a-f]+)$",
                              result.stdout, re.MULTILINE)
    check(fingerprints == [OWNER_CERT], "Bachata release signer mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("apk", type=Path)
    parser.add_argument("--unsigned", action="store_true", help="Only during preparation for signing")
    args = parser.parse_args()
    verify(args.apk)
    verify_signature(args.apk, args.unsigned)
    print("Unsigned artifact only" if args.unsigned else "Verified Bachata S4 GitHub release signer")
