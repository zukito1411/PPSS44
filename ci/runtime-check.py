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
            if c.startswith("Lorg/libsdl/"):print("SDL",c,m.get_name())
            if not m.get_code():continue
            code=[(i.get_name(),i.get_output()) for i in m.get_instructions()]
            if c=="Lo62;" and m.get_name()=="s":
                keep=lambda idx,t: 75<=idx<=100 or 128<=idx<=144 or 256<=idx<=335
            elif c in ("Lp62;","Le62;","Lq62;","Lcom/bachatas4/android/runtime/process/NativeRuntimeService;"):
                keep=lambda idx,t: 'Le62;' in t or 'Lg62;' in t or 'Lp62;' in t or 'NativeRuntimeService;->a()Z' in t or 'ParcelFileDescriptor;->' in t or m.get_name() in ('a','b') or 'const-string' in t
            elif c=="Ltu0;" and m.get_name()=="s":
                keep=lambda idx,t: 1910<=idx<=1980 or 'XDG_' in t or 'FEX_' in t or 'HOME' in t or '"-g"' in t
            elif c=='Lf62;':
                keep=lambda idx,t: 'const-string' in t or 'StringBuilder;->append' in t or 'String;->concat' in t
            else:continue
            print("FUNC",c,m.get_name())
            for idx,(op,t) in enumerate(code):
                if keep(idx,t) and len(t)<320:print("ARG",idx,op,t)
    binary=apk.read("lib/arm64-v8a/libbachata_native_runtime.so")
    for line in sorted(set(re.findall(rb'[\x20-\x7e]{4,180}',binary))):
        if re.search(rb'^.*(bachata.*(runtime|window)|[Vv]ulkan.*(android|[Dd]river)|[Bb]achata.*[Ww]indow|SDLActivity|onNativeExit|[Nn]ative [Rr]untime|[Nn]ative (environment|argument)|[Ii]nvalid environment|libmain_hook|^.*BACHATA_(DEV_DIR|NATIVE)|^(--bachata|FEX_))',line):
            print('JNI',line.decode())
    print('LOADER',hashlib.sha256(apk.read("lib/arm64-v8a/libbachata_host_loader.so")).hexdigest())
    print('FILES',[a['path'] for a in json.loads(apk.read('assets/runtime/manifest.json'))['files'] if a['path'].startswith('host/')][:55])
