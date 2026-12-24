"""Fail the release if the app, native runtime or Android integration is incomplete."""
import hashlib
import io
import json
import re
import sys
from zipfile import ZipFile


def check(ok, detail):
    if not ok:
        raise SystemExit("Invalid Android package: " + detail)


def arm64(blob, name):
    check(blob[:5] == b'\x7fELF\x02' and blob[18:20] == b'\xb7\x00', name)


with ZipFile(sys.argv[1]) as apk:
    check(apk.testzip() is None, "bad APK CRC")
    for name in ('index.html', 'home.js', 'logo.png', 'ppss44-default.json'):
        check(apk.getinfo('assets/' + name).file_size > 0, name)
    check(hashlib.sha256(apk.read('assets/drivers/turnip-gen8-EMULATOR.zip')).hexdigest() ==
          '5144c05fc8f724cd282807e3c3a2acfb3524df743f8c8ef9591e93744f097297', 'Gen8 driver')
    from bionic import check_native
    check_native(apk)
    v41 = apk.read('assets/drivers/Turnip_Gen8_V41.zip')
    check(hashlib.sha256(v41).hexdigest() == '7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906', 'Gen8 V41')
    with ZipFile(io.BytesIO(v41)) as z:
        meta = json.loads(z.read("meta.json"))
        blob = z.read(meta["libraryName"])
        arm64(blob, "V41")
        check(b"libc.so" in blob and b"libc.so.6" not in blob, "V41 Android ABI")
    check(b'da3f9ea9' in apk.read("assets/licenses/mesa-gen8-v41-NOTICE.txt"), "V41 license")
    check(hashlib.sha256(apk.read("lib/arm64-v8a/libppss44_modern_loader.so")).hexdigest() ==
          "d16a74d8912546dbaff0fb580861170aca887c989e6dad3f5007f3a01decfb11", "Modern loader")
    updated = apk.read('assets/drivers/gen8-v5.zip')
    check(hashlib.sha256(updated).hexdigest() ==
          '77f4435ceb1944c3bceacfbc9949f1c7b3d9b51cac3c6ef238bc8f8aa0bbf03e', 'Gen8 v5 checksum')
    check(b'9c7e022' in apk.read('assets/licenses/mesa-gen8-v5-NOTICE.txt'), 'Gen8 v5 notice')
    with ZipFile(io.BytesIO(updated)) as driver:
        meta = json.loads(driver.read('meta.json'))
        check(meta['schemaVersion'] == 1 and meta['abi'] == 'linux-aarch64-glibc', 'Gen8 metadata')
        arm64(driver.read(meta['libraryName']), 'Gen8 v5')
    for lib in ('bachata_host_loader', 'bachata_custom_vulkan'):
        arm64(apk.read('lib/arm64-v8a/lib' + lib + '.so'), lib)
    dex = [apk.read(n) for n in apk.namelist() if re.fullmatch(r'classes\d*\.dex', n)]
    for cls in ('com/bachatas4/android/DeckActivity', 'com/bachatas4/android/MainActivity',
                'com/bachatas4/android/LinkedGames', 'space/co/ppss44/GameFolder',
                'com/bachatas4/android/runtime/process/NativeRuntimeBridge', 'org/libsdl/app/SDLActivity',
                'com/bachatas4/android/runtime/process/GameService', 'org/libsdl/app/SDLAudioManager',
                'space/co/ppss44/BootPlan', 'space/co/ppss44/GameScan',
                'com/bachatas4/android/service/EmulationService', 'space/co/ppss44/SaveVault'):
        check(any(('L' + cls + ';').encode() in d for d in dex), cls)
    xml = apk.read('AndroidManifest.xml')
    for value in ('space.co.ppss44.integrated', 'com.bachatas4.android.DeckActivity',
                  'com.bachatas4.android.runtime.process.GameService', ':ppss44_game', 'android.permission.MANAGE_EXTERNAL_STORAGE'):
        check(value.encode('utf-16le') in xml or value.encode() in xml, value)
    for engine, count in [('shadps4', 86), ('box64', 118)]:
        records = json.loads(apk.read('runtime-settings/' + engine + '.json'))
        check(len(records) == count and all(r['title'] and len(r['help']) >= 20 for r in records), engine + ' help')
    data = json.loads(apk.read('assets/runtime/manifest.json'))
    check(data.get('schemaVersion') == 2, 'runtime schema')
    entries = data['files']
    with ZipFile(io.BytesIO(apk.read('assets/runtime/runtime.zip'))) as z:
        names = {f['path'] for f in entries}
        check(len(names) == len(entries) == len(z.infolist()) and names == set(z.namelist()), 'inventory')
        for record in entries:
            name = record['path']
            payload = z.read(name)
            check(len(payload) == record['size'] and
                  hashlib.sha256(payload).hexdigest() == record['sha256'], name)
        for name in ('host/shadps4-arm64-fex', 'modern/host/shadps4-arm64-fex', 'host/ld-linux-aarch64.so.1',
                     'host/lib/libvulkan_vortek.so'):
            arm64(z.read(name), name)
            print(name, z.getinfo(name).file_size, 'bytes')
        check(z.getinfo('host/shadps4-arm64-fex').file_size > 1_000_000, 'missing engine')
        alt = z.read('modern/host/shadps4-arm64-fex')
        check(b"--bachata-contract" in alt, "protocol 2")
        check(len(alt)>1_000_000 and alt != z.read("host/shadps4-arm64-fex"), 'second ARM64 engine')
        check("bin/shadps4" not in names and "host/box64" not in names, 'unexpected desktop probe')
        print('Verified', len(entries), 'runtime files and Android integration.')
