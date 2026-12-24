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
    for n in apk.namelist():
        if n.startswith("lib/arm64-v8a/"): native(n, apk.read(n))
        if n.startswith("assets/") and (re.search(r"bionic|runtime|driver|vulkan|shadps4|turnip|bachata|15000",n,re.I) or apk.getinfo(n).file_size>4000000):
            print("ASSET",n,apk.getinfo(n).file_size)
            if n.endswith("/manifest.json"): print("VERSION",apk.read(n)[:260])
            if n.endswith(".zip"):
                with ZipFile(BytesIO(apk.read(n))) as z:
                    for p in z.namelist():
                        if re.search(r"shadps4|bionic|vulkan|bachata",p,re.I) or z.getinfo(p).file_size>5000000:
                            print("MEMBER",p,z.getinfo(p).file_size)
                            blob=z.read(p)
                            if blob[:4]==b"\x7fELF": native(p,blob)
