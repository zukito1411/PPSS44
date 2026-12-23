"""Generate tiny dummy save archives without any game or user data."""
import hashlib, json, struct, sys, zlib
from pathlib import Path
from zipfile import ZipFile

root = Path(sys.argv[1])
sfo = struct.pack('<5I4I', 0x46535000, 0x101, 36, 48, 1, 0, 10, 12, 0)
sfo += b'TITLE_ID\0\0\0\0CUSA15000\0\0\0'
for i, name in enumerate(('first', 'second')):
    data = bytes([i]) * 128
    files = {'sce_sys/param.sfo': sfo, 'memory.dat': data, 'sce_backup/memory.dat': data}
    slot = dict(directoryName='sce_sdmemory', files=[])
    with ZipFile(root / (name + '.zip'), 'w') as z:
        for path, blob in files.items():
            z.writestr('saves/sce_sdmemory/' + path, blob)
            slot['files'].append(dict(path=path, size=len(blob), crc32=zlib.crc32(blob),
                                 sha256=hashlib.sha256(blob).hexdigest()))
        z.writestr('manifest.json', json.dumps(dict(formatVersion=1, namespace='CUSA15000',
                                                    localUserId=1000, slots=[slot])))
with ZipFile(root / 'other.zip', 'w') as z:
    z.writestr('10000001_CUSA18758_sce_sdmemory/memory.dat', bytes([1]) * 128)
