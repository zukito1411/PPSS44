"""Extract only native runtime components from the checksum-pinned release."""
from pathlib import Path
from zipfile import ZipFile
import sys

with ZipFile(sys.argv[1]) as apk:
    print("Native integration", [p for p in apk.namelist() if p.startswith(('lib/arm64-v8a/', 'assets/runtime/'))])
    for source, dest, names in [
        ('assets/runtime', 'assets-runtime', ['runtime.zip', 'manifest.json']),
        ('lib/arm64-v8a', 'jniLibs/arm64-v8a', ['libbachata_host_loader.so',
         'libbachata_host_box64.so', 'libXss.so', 'libxkbcommon.so'])
    ]:
        target = Path('staging') / dest
        target.mkdir(parents=True, exist_ok=True)
        for name in names:
            item = source + '/' + name
            if name in ('libXss.so', 'libxkbcommon.so') and item not in apk.namelist():
                continue
            print('Staging', item)
            (target / name).write_bytes(apk.read(item))
