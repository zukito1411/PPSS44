"""Combine the reskinned Android resources/code and the original release payload."""
import json
import re
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

CATALOGS = {"runtime-settings/shadps4.json": 95, "runtime-settings/ps5.json": 19}
HOME = ("index.html", "home.css", "home.js", "logo.png")
SHELL = {"AndroidManifest.xml", "resources.arsc", "classes.dex"}
NOTICE = "assets/licenses/PPSS44/"


def signature(name):
    return bool(re.fullmatch(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|EC|DSA))", name, re.I))


def settings(name, data):
    rows = json.loads(data)
    copy = Path("presentation", Path(name).stem + ".txt").read_text().splitlines()
    if len(rows) != len(copy) or len(rows) != CATALOGS[name]:
        raise ValueError(f"Catalog changed in {name}")
    for row, line in zip(rows, copy):
        key, title, help_text = line.split("|")
        if row["id"] != key or not title.strip() or len(help_text) < 20:
            raise ValueError(f"Check wording for {key} in {name}")
        row.update(title=title, help=help_text)
    return (json.dumps(rows, indent=2, ensure_ascii=False) + "\n").encode()


def check_roundtrip(before, after):
    """Reject any unplanned code differences after Android bytecode assembly."""
    def files(root):
        return {f.relative_to(root) for f in root.rglob("*.smali")}

    paths = files(before)
    if len(paths) != 5256 or paths != files(after):
        raise ValueError("Changed application class inventory")
    for path in paths:
        a, b = (before / path).read_bytes(), (after / path).read_bytes()
        if a == b:
            continue
        if path.name == "SDLActivity.smali":
            # The assembler elides redundant zero initializers in SDL's static fields.
            fields = rb"(?m)^(\.field (?:public|protected) static [\w$]+:[^\n= ]+) = (?:false|null|0x0)$"
            a, b = (re.sub(fields, rb"\1", data) for data in (a, b))
        a = a.replace(b"    # 1.10f", b"    # 1.1f").replace("…".encode(), b"\\u2026")
        if a.replace(b"\n\n", b"\n") != b.replace(b"\n\n", b"\n"):
            raise ValueError(f"Unexpected DEX round trip in {path}")
    print(f"Verified {len(paths)} round-tripped Android classes")


def package(source, shell, presentation, dest):
    with ZipFile(source) as base, ZipFile(shell) as ui, ZipFile(dest, "w") as out:
        for z in (base, ui):
            for entry in z.infolist():
                name = entry.filename
                is_ui = name in SHELL or name.startswith("res/")
                if is_ui != (z is ui) or signature(name) or entry.is_dir():
                    continue
                if name in CATALOGS:
                    out.writestr(name, settings(name, z.read(entry)), compress_type=ZIP_STORED)
                    continue
                # Preserve the source compression method. zipalign adds fresh padding later.
                info = ZipInfo(name, entry.date_time)
                info.compress_type = entry.compress_type
                with z.open(entry) as src, out.open(info, "w") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
        for name in HOME:
            out.write(Path("app/assets", name), "assets/ppss44/" + name, compress_type=ZIP_DEFLATED)
        out.write(presentation, "classes2.dex", compress_type=ZIP_STORED)
        out.write("presentation/NOTICE.txt", NOTICE + "NOTICE.txt", compress_type=ZIP_DEFLATED)
        out.write("COPYING", NOTICE + "COPYING", compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    source, work, dest = map(Path, sys.argv[1:])
    check_roundtrip(work / "app/smali", work / "roundtrip/smali")
    package(source, work / "shell.apk", work / "dex/classes.dex", dest)
