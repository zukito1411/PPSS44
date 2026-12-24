"""Keep upstream license text and record the source of the selected build."""
from pathlib import Path
from zipfile import ZipFile
import sys
out = Path(sys.argv[2])
with ZipFile(sys.argv[1]) as apk:
    notice = apk.read("assets/licenses/mesa-turnip-main-27.0-bionic-NOTICE.txt").decode()
    (out/"adrenotools.txt").write_bytes(apk.read("assets/licenses/ps5-core/libadrenotools-BSD-2-Clause.txt"))
(out/"mesa-gen8-v41-NOTICE.txt").write_text("""Turnip Gen8 V41 · Android ARM64
Package: assets/drivers/Turnip_Gen8_V41.zip
Source: https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/tag/v27-r4
Mesa revision: da3f9ea9b11fc3cf1967a4893a6a78d284652d52
SHA-256: 7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906

""" + notice[notice.index("The Mesa Freedreno"):])
