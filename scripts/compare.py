"""Compare an owner candidate with the exact published v0.2.8, including the signed original manifest."""
import json,sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from package_skin import CATALOGS, HOME, NOTICE, guide, signature
from verify_owner import catalog_payload, check, classes, verify

base, candidate, report = map(Path, sys.argv[1:])
def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for buf in iter(lambda:f.read(1048576),b""): h.update(buf)
    return h.hexdigest()
def hashed(z,n):
    h=sha256()
    with z.open(n) as f:
        for buf in iter(lambda:f.read(1048576),b""): h.update(buf)
    return h.hexdigest()
input_sha=digest(base)
check(input_sha=="484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f","Wrong baseline APK")
verify(candidate)
with ZipFile(base) as a, ZipFile(candidate) as b:
    def original_files(z):
        return {n for n in z.namelist() if not n.endswith("/") and not signature(n) and not n.startswith('res/')}
    extras = {"classes2.dex",NOTICE+"NOTICE.txt",NOTICE+"COPYING"}|{"assets/ppss44/"+n for n in HOME}
    check(original_files(a)|extras==original_files(b),"Unexpected files outside the resource table")
    keep=original_files(a)-{"classes.dex","resources.arsc",*CATALOGS}
    pairs={}
    for name in sorted(keep):
        old=hashed(a,name)
        check(old==hashed(b,name),"Changed bytes in "+name)
        check(a.getinfo(name).compress_type==b.getinfo(name).compress_type,name+" compression")
        if name.startswith(("lib/","assets/runtime/","assets/drivers/")) or name=="AndroidManifest.xml":
            pairs[name]=old
    libraries=[n for n in pairs if n.startswith("lib/") and n.endswith(".so")]
    drivers=[n for n in pairs if n.startswith("assets/drivers/") and n.endswith(".zip")]
    check(len(libraries)==17 and len(drivers)==11,"Release inventory mismatch")
    for name, count in CATALOGS.items():
        check(catalog_payload(a.read(name),count)==catalog_payload(b.read(name),count),name+" options")
    check(b.read("assets/ppss44/guide.js")==guide(),"Guide or settings source changed")
    check(classes(a.read("classes.dex"))==classes(b.read("classes.dex")),"Primary class mismatch")
    for name in ("libbachata_native_runtime.so","libbachata_ps5_runtime.so","libbachata_host_loader.so"):
        check("lib/arm64-v8a/"+name in libraries,name)
    message=b"host identity check failed"
    check(message in b.read("lib/arm64-v8a/libbachata_native_runtime.so").lower(),"Missing original host check")
    data={"original_apk_sha256":input_sha,"candidate_sha256":digest(candidate),
          "package":"com.bachatas4.android.github","manifest_identical":True,
          "unchanged_non_ui_files_including_manifest":len(keep),"original_classes":5256,
          "libraries":len(libraries),"driver_packages":len(drivers),"catalogs_display_text_only":CATALOGS,
          "host_identity_check":"Original engine unchanged. Owner signature and device launch required.",
          "runtime_tested":False,"matching_sha256":pairs}
    report.write_text(json.dumps(data,indent=2)+"\n")
    print("Matched",len(keep),"original files including binary manifest, engines and driver packages.")
