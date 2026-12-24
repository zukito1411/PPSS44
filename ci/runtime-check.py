"""Inventory published native dependencies and interface names without executing foreign code."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import hashlib, json, subprocess, re, tempfile

def download(name, url, expected):
    subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", name], check=True)
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
        raise ValueError("Checksum mismatch")
    return ZipFile(name)

def native(name, data):
    with tempfile.NamedTemporaryFile() as temp:
        temp.write(data)
        temp.flush()
        info = subprocess.check_output(["readelf","-d",temp.name],text=True)
        print("ELF",name,len(data),hashlib.sha256(data).hexdigest()[:14],re.findall(r'Shared library: \[(.*?)\]',info))
    if re.search("shad|bachata|runtime",name):
        keys = set(re.findall(rb'\b(?:BACHATA_|SHADPS4_|SDL_VULKAN_|VK_ICD_)[A-Z_0-9]{2,70}\b',data))
        print("FLAGS",name,sorted(v.decode() for v in keys))
        print("ARGS",name,sorted(x.decode() for x in set(re.findall(rb'--[a-z-]{3,40}\x00',data)) if b'bachata' in x or b'root' in x or b'game' in x or b'vulkan' in x))

with download("v41.zip","https://github.com/StevenMXZ/Adreno-Tools-Drivers/releases/download/v27-r4/Turnip_Gen8_V41.zip",
              "7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906") as v:
    print("META",json.loads(v.read("meta.json")))
    for n in v.namelist():
        if n.endswith(".so"): native(n, v.read(n))
with download("android.apk","https://github.com/JICA98/Bachata-S4/releases/download/v0.2.8/bachatas4-0.2.8-release.apk",
              "484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f") as apk:
    print("NATIVE",json.loads(apk.read("assets/runtime/native-runtime.json")))
    import site,sys
    subprocess.run([sys.executable,"-m","pip","install","--user","-q","androguard==4.1.3","loguru"],check=True)
    site.addsitedir(site.getusersitepackages())
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    for n in apk.namelist():
        if not (n.startswith("classes") and n.endswith(".dex")):continue
        d=DEX(apk.read(n))
        for m in d.get_encoded_methods():
            c=m.get_class_name()
            if c.startswith("Lorg/libsdl/") and (m.get_access_flags()&0x100):print("SDL",c,m.get_name(),m.get_descriptor())
            if not m.get_code():continue
            code=[(i.get_name(),i.get_output()) for i in m.get_instructions()]
            if c=="Le42;" and any("Map$Entry" in t for op,t in code):
                print("ENV",c,m.get_name())
                relevant=[i for i,(op,t) in enumerate(code) if "Map$Entry;" in t]
                for idx,(op,t) in enumerate(code):
                    if any(abs(i-idx)<19 for i in relevant):print("PAIR",idx,op,t[:175])
            if c=='Ltu0;' and m.get_name()=='s':
                for idx,(op,t) in enumerate(code):
                    if 1765<=idx<=1800 or 1874<=idx<=1914 or 1931<=idx<=1942:print("CFG",idx,op,t[:210])
            if any('"FEX_MAXINST"' in t for op,t in code) and c!="Ltu0;":
                print("FEX",c,m.get_name(),[t for op,t in code if 'const-string' in op and len(t)<66][:50])
    blob=apk.read("lib/arm64-v8a/libbachata_native_runtime.so")
    print("SDLVER",sorted(set(re.findall(rb'\b(?:SDL[ -]?)?3\.[0-9]{1,2}\.[0-9]{1,2}\b',blob)))[:60])
    print("SDLFILES",[(r['name'],r['revision']) for r in json.loads(apk.read('assets/runtime/manifest.json'))['components'] if 'sdl' in r['name'].lower()])
    print('BUNDLED', [n for n in apk.namelist() if re.search('SDL|sdl|license.*[Aa]dreno|[Tt]urnip.*[Bb]ionic.*txt',n)][:30])
