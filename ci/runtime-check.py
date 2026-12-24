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
            if "NativeRuntime" in c or "NativeRuntime" in m.get_descriptor():
                print("ABI",c,m.get_name(),m.get_descriptor())
            if not m.get_code():continue
            code=[(i.get_name(),i.get_output()) for i in m.get_instructions()]
            matches=[idx for idx,(op,t) in enumerate(code) if re.search(r'NativeRuntimeBridge;->run|--bachata-contract|--bachata-game-files|BACHATA_VULKAN_LOAD_MECHANISM|BACHATA/1 HELLO version=|BACHATA_VULKAN_TMPDIR|libbachata_native_runtime\.so|^.*"BACHATA_VULKAN_DRIVER_DIR"|^.*"--override-root"',t)]
            if not matches: continue
            print("FUNC",c,m.get_name(),m.get_descriptor())
            for idx,(op,t) in enumerate(code):
                if op.startswith("const-string") or any(abs(idx-j)<(27 if "NativeRuntimeBridge;->run" in code[j][1] else 9) for j in matches):
                    if len(t)<220:print("ARG",idx,op,t)
    blob=apk.read("lib/arm64-v8a/libbachata_native_runtime.so")
    for line in sorted(set(re.findall(rb'[\x20-\x7e]{4,180}',blob))):
        if re.search(rb'contract|^BACHATA/|^--(bachata|override)|^.*game.files.*[.](json|toml)|^.*[Bb]achata.*[Dd]river|^.*[Bb]achata.*[Rr]oot|^[a-z]+-[a-z0-9]{2,8}-v[0-9]$',line):
            print("IPC",line.decode())
