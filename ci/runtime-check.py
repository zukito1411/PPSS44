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
            if not m.get_code():continue
            if c=='Lcom/bachatas4/android/service/EmulationService;' and m.get_name() in ("f","h"):
                print("SESSION",c,m.get_name(),m.get_descriptor())
                for idx,i in enumerate(m.get_instructions()):
                    t=i.get_output()
                    if i.get_name()=='const-string' or ('->' in t and re.search("Path|FilesDir|Dir\\(|File;->|getNative|LibraryDir",t)):
                        print("PATH",idx,t[:190])
            if c=="Lj60;" and m.get_name()=="w" and "Lb91;" in m.get_descriptor():
                for idx,i in enumerate(m.get_instructions()):
                    if i.get_name()=='const-string':print("OPT",idx,i.get_output()[:100])
            if c=="Ltu0;" and m.get_name()=="s":
                for idx,i in enumerate(m.get_instructions()):
                    if 1912<=idx<=1933:print("RUNTIME",idx,i.get_name(),i.get_output()[:130])
    print("NOTICE",apk.read("assets/licenses/mesa-turnip-main-27.0-bionic-NOTICE.txt")[:490])
