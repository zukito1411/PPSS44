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
    for n in apk.namelist():
        if n.endswith(".dex") and n.startswith("classes"):
            keys=set(re.findall(rb'[\x20-\x7e]{4,140}',apk.read(n)))
            for k in sorted(keys):
                if re.search(rb'bionic|BACHATA_VULKAN|bachata_native|BACHATA/|linker64|^--bachata|^--native|BACHATA_NATIVE|NativeRuntime|[aA]drenotools', k):
                    print('API',k.decode())
        if n.endswith(("native_runtime.so","custom_vulkan.so")):
            blob=apk.read(n)
            Path("native.so").write_bytes(blob)
            info=subprocess.check_output(["readelf","-hW","-lW","--dyn-syms","native.so"],text=True)
            for l in info.splitlines():
                if re.search(r'Entry point|interpreter|Java_|JNI_OnLoad|bachata|^.*\bmain$',l):
                    print("SYM",l[:300])
            for line in sorted(set(re.findall(rb'[\x20-\x7e]{4,180}',blob))):
                if re.search(rb'BACHATA/|BACHATA_NATIVE|adrenotools|libbachata|DRIVER_DIR|^.*HELLO |^.*READY |^.*SURFACE |^.*FRAME |bachata-socket|BACHATA_VULKAN_LOAD|^.*VK_DRIVER|^[^ ]*bionic.*[.](so|txt)|^.*[Bb]achata.*[Bb]ionic|^.*[Bb]achata.*[Vv]ulkan.* ',line):
                    print("IPC",line.decode())
